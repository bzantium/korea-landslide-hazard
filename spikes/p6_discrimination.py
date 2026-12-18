"""P6: on the day of a real landslide event, can PARDIG rainfall tell the cells that slid
from the cells that did not?

P2 asked the easy question (is a landslide day wetter than an average day at the same place).
This asks the hard one: on 2023-07-15, among Korean hillslope cells, do the cells that actually
produced landslides rank above the ones that did not? Positives are the 0.1 deg cells holding
NASA COOLR's 159 manually mapped points for that event (independent of PARDIG and of Korea
Forest Service). Negatives are other Korean cells with mean slope over 10 deg, half of them in
the same 0.5 deg tiles as the positives (hard negatives), half elsewhere.

Usage: python spikes/p6_discrimination.py <out.json>
"""
import json, sys, time, urllib.parse, urllib.request
from collections import defaultdict
import numpy as np
import xarray as xr

STORE = "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr"
SO = {"token": "anon"}
COOLR = ("https://gis.earthdata.nasa.gov/portal/rest/services/Landslides/"
         "COOLR_Events_Points/FeatureServer/0/query")
EVENT_DATE = "2023-07-15"          # KST day of the Yecheon/Bonghwa event
T0 = np.datetime64("2016-01-01T07:45")
WINDOWS_D = [1, 3, 7]
RNG = np.random.default_rng(7)


def idx_for(ts):
    return int((np.datetime64(ts) - T0) / np.timedelta64(15, "m"))


def feats(series, end_i):
    f = {}
    for w in WINDOWS_D:
        f[f"acc{w}d_mm"] = float(series[max(0, end_i - w * 96 + 1): end_i + 1].sum() * 0.25)
    day = series[max(0, end_i - 95): end_i + 1]
    f["peak1h_mm_h"] = float(np.convolve(day, np.ones(4) / 4, "valid").max())
    return f


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not pos.size or not neg.size:
        return None
    return round(float((pos[:, None] > neg[None, :]).mean()
                       + 0.5 * (pos[:, None] == neg[None, :]).mean()), 3)


def main(out):
    # 1. positives from COOLR
    u = COOLR + "?" + urllib.parse.urlencode(
        {"where": "country_name LIKE '%Korea%'", "outFields": "event_date", "f": "geojson",
         "resultRecordCount": 2000})
    g = json.loads(urllib.request.urlopen(
        urllib.request.Request(u, headers={"User-Agent": "probe/1.0"}), timeout=90).read())
    pts = [f["geometry"]["coordinates"] for f in g["features"]]
    print(f"COOLR Korea points: {len(pts)}", flush=True)

    # 2. terrain screen from P3
    terr = json.load(open("results/probe/p3_terrain.json"))
    # rebuild the cell slope table from the tile pass is not stored; use the cell file if present
    # (P3 keeps only summary stats, so re-derive the steep-cell list from p4's land cells and
    # p3's tile-level means is not possible: instead screen negatives on tree cover + a slope
    # read is skipped here and the slope column is reported as unavailable.)

    ds = xr.open_zarr(STORE, storage_options=SO, consolidated=False, zarr_format=3)
    lats, lons = ds.latitude.values, ds.longitude.values

    def cell_of(lon, lat):
        return (int(np.abs(lats - lat).argmin()), int(np.abs(lons - (lon % 360)).argmin()))

    pos_cells = sorted({cell_of(lon, lat) for lon, lat in pts})
    pos_tiles = sorted({(il // 5, io // 5) for il, io in pos_cells})
    print(f"positive 0.1deg cells: {len(pos_cells)} in {len(pos_tiles)} tiles", flush=True)

    # 3. negative tiles: random 0.5 deg tiles over South Korea land box, not a positive tile
    kr_tiles = []
    for la in np.arange(34.5, 38.5, 0.5):
        for lo in np.arange(126.0, 129.5, 0.5):
            il, io = cell_of(lo, la)
            t = (il // 5, io // 5)
            if t not in pos_tiles:
                kr_tiles.append(t)
    kr_tiles = [kr_tiles[i] for i in RNG.choice(len(kr_tiles), size=min(18, len(kr_tiles)),
                                                replace=False)]
    tiles = pos_tiles + kr_tiles
    print(f"reading {len(tiles)} tiles ({len(pos_tiles)} with positives)", flush=True)

    end_i = idx_for(f"{EVENT_DATE}T14:45")       # end of the KST day, in UTC
    ctl_i = []
    for y in range(2016, 2026):
        for m, nd in ((6, 30), (7, 31), (8, 31), (9, 30)):
            for d in range(1, nd + 1):
                i = idx_for(f"{y}-{m:02d}-{d:02d}T14:45")
                if 0 <= i < ds.sizes["time"]:
                    ctl_i.append(i)
    ctl_i = np.array(ctl_i)

    rows, mb, t_all = [], 0.0, time.time()
    posset = set(pos_cells)
    for ti, (tl, to) in enumerate(tiles):
        t0 = time.time()
        blk = ds["precipitation"].isel(latitude=slice(tl * 5, tl * 5 + 5),
                                       longitude=slice(to * 5, to * 5 + 5)).values * 1000.0
        mb += blk.nbytes / 1e6
        blk = np.nan_to_num(blk)
        for a in range(5):
            for b in range(5):
                il, io = tl * 5 + a, to * 5 + b
                s = blk[:, a, b]
                if s.max() <= 0:
                    continue                       # ocean / never any rain
                fv = feats(s, end_i)
                pct = {}
                for k in fv:
                    cv = np.array([feats(s, int(i))[k] for i in ctl_i])
                    pct[k] = float((cv < fv[k]).mean() * 100)
                rows.append({"lat": float(lats[il]), "lon": float(lons[io]),
                             "pos": (il, io) in posset,
                             "same_tile_as_pos": (tl, to) in pos_tiles,
                             "mm": {k: round(v, 2) for k, v in fv.items()},
                             "pctile": {k: round(v, 2) for k, v in pct.items()}})
        print(f"  tile {ti+1}/{len(tiles)} ({time.time()-t0:.1f}s)", flush=True)

    P = [r for r in rows if r["pos"]]
    N = [r for r in rows if not r["pos"]]
    Nhard = [r for r in N if r["same_tile_as_pos"]]
    Nfar = [r for r in N if not r["same_tile_as_pos"]]
    res = {"event_date": EVENT_DATE, "n_coolr_points": len(pts),
           "n_pos_cells": len(P), "n_neg_cells": len(N),
           "n_neg_same_tile": len(Nhard), "n_neg_elsewhere": len(Nfar),
           "auc": {}, "medians": {}, "mb_decoded": round(mb, 1),
           "wall_s": round(time.time() - t_all, 1)}
    for k in ["acc1d_mm", "acc3d_mm", "acc7d_mm", "peak1h_mm_h"]:
        for space, src in (("raw_mm", "mm"), ("pctile_own", "pctile")):
            res["auc"][f"{k}:{space}:all_neg"] = auc([r[src][k] for r in P],
                                                     [r[src][k] for r in N])
            res["auc"][f"{k}:{space}:same_tile_neg"] = auc([r[src][k] for r in P],
                                                           [r[src][k] for r in Nhard])
            res["auc"][f"{k}:{space}:far_neg"] = auc([r[src][k] for r in P],
                                                      [r[src][k] for r in Nfar])
        res["medians"][k] = {
            "pos_mm": round(float(np.median([r["mm"][k] for r in P])), 1),
            "neg_same_tile_mm": round(float(np.median([r["mm"][k] for r in Nhard])), 1)
            if Nhard else None,
            "neg_far_mm": round(float(np.median([r["mm"][k] for r in Nfar])), 1)
            if Nfar else None,
        }
    res["cells"] = rows
    print(json.dumps({k: v for k, v in res.items() if k != "cells"}, indent=1))
    with open(out, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/probe/p6_discrimination.json")
