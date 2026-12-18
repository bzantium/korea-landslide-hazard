"""M1: the 30 m terrain stack for Korea, aggregated to the 0.1 deg PARDIG grid.

Reads Copernicus DEM GLO-30 tiles at native resolution over /vsicurl (anonymous, no account),
computes slope and a Laplacian curvature per 30 m pixel, then bins pixels into 0.1 deg cells.
P11 measured one tile at 7.9 s and 713 MB peak RSS, so the whole country is a few minutes and only
one tile is ever in memory.

Pixels are binned by coordinate, never by fixed blocks inside a tile. A 1-degree DEM tile starts at
a whole degree while a PARDIG cell centred on 36.0 spans 35.95 to 36.05, so fixed blocks sit half a
cell off the target grid and every cell on a tile edge straddles two tiles. Accumulating sums and
counts per cell fixes both at once: partial cells from adjacent tiles simply add up. (The first
version of this file used fixed blocks and reported 596 land cells with a median slope of 3.8
degrees, against P3's 1,418 cells and 11.4 degrees. The disagreement is what caught it.)

Every statistic here is additive across tiles for that reason, so there are no percentiles: the
steepness distribution is carried by the f10/f15/f25 fractions and slope_max, and curvature by
concave_frac, all of which combine across tile boundaries without bias.

Why Laplacian curvature and not TWI: a topographic wetness index needs flow accumulation routed
across tile seams and a library this environment does not have (richdem, pysheds, whitebox). TWI is
one of the two static predictors that rank consistently in Korean landslide work, so this is a real
gap and the post says so rather than substituting something and calling it TWI.

Per 0.1 deg cell:
  slope_mean, slope_max   degrees
  relief                  max minus min elevation, m
  f10, f15, f25           fraction of valid pixels steeper than 10/15/25 degrees
  curv_mean               mean Laplacian curvature (negative = concave = convergent)
  concave_frac            fraction of pixels with negative curvature
  elev_mean               m
  land_frac               fraction of pixels with valid elevation

Usage: python static/build_terrain.py [--out results/features/terrain_0p1.npz]
"""

import argparse
import json
import os
import pathlib
import resource
import time

import numpy as np
import rasterio

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
LAT0, LAT1 = 33.0, 38.7
LON0, LON1 = 125.5, 129.8
CELL = 0.1

SUMS = ("n_valid", "n_px", "slope_sum", "curv_sum", "elev_sum",
        "f10_n", "f15_n", "f25_n", "concave_n")


def rss_mb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)


def tile_url(lat, lon):
    n = f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"
    return f"/vsicurl/{BASE}/{n}/{n}.tif", n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/features/terrain_0p1.npz")
    ap.add_argument("--limit-tiles", type=int, default=0)
    a = ap.parse_args(argv)

    lat_c = np.round(np.arange(np.ceil(LAT0 * 10) / 10, LAT1 + 1e-9, CELL), 1)
    lon_c = np.round(np.arange(np.ceil(LON0 * 10) / 10, LON1 + 1e-9, CELL), 1)
    n_lat, n_lon = lat_c.size, lon_c.size
    nbin = n_lat * n_lon

    agg = {k: np.zeros(nbin) for k in SUMS}
    agg["slope_max"] = np.full(nbin, -np.inf)
    agg["elev_max"] = np.full(nbin, -np.inf)
    agg["elev_min"] = np.full(nbin, np.inf)

    tiles = [(la, lo)
             for la in range(int(np.floor(LAT0)), int(np.floor(LAT1)) + 1)
             for lo in range(int(np.floor(LON0)), int(np.floor(LON1)) + 1)]
    if a.limit_tiles:
        tiles = tiles[: a.limit_tiles]

    found, missing, t_all = 0, [], time.time()
    for i, (la, lo) in enumerate(tiles, 1):
        url, _ = tile_url(la, lo)
        try:
            with rasterio.open(url) as src:
                z = src.read(1).astype("float32")
                tr = src.transform
                nod = src.nodata
        except Exception as e:  # ocean tiles are simply absent from GLO-30
            missing.append(f"N{la}E{lo}")
            print(f"  [{i}/{len(tiles)}] N{la}E{lo} absent ({type(e).__name__})", flush=True)
            continue
        found += 1

        # Land mask: GLO-30 stores sea as elevation 0 rather than nodata, so a coastal tile would
        # otherwise come out as 100% land, flat, and drag the national median slope from 11 deg to
        # 4.6. Requiring z > 0 is what P3 did and what the two disagreeing numbers exposed. It also
        # drops genuine land at exactly 0 m, which is a rounding error here and cannot host a
        # rainfall-triggered landslide anyway.
        valid = np.isfinite(z) & (z > 0)
        if nod is not None:
            valid &= z != nod
        zf = np.where(valid, z, 0.0).astype("float32")

        dy = abs(tr.e) * 110540.0
        dx = abs(tr.a) * 111320.0 * np.cos(np.radians(la + 0.5))
        gy, gx = np.gradient(zf, dy, dx)
        slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")
        gyy, _ = np.gradient(gy, dy, dx)
        _, gxx = np.gradient(gx, dy, dx)
        curv = (gxx + gyy).astype("float32")

        h, w = z.shape
        py = tr.f + (np.arange(h) + 0.5) * tr.e   # tr.e is negative: rows run north to south
        px = tr.c + (np.arange(w) + 0.5) * tr.a
        li = np.rint((py - lat_c[0]) / CELL).astype(np.int32)
        oi = np.rint((px - lon_c[0]) / CELL).astype(np.int32)
        ok_y = (li >= 0) & (li < n_lat)
        ok_x = (oi >= 0) & (oi < n_lon)
        if not ok_y.any() or not ok_x.any():
            print(f"  [{i}/{len(tiles)}] N{la}E{lo} outside the box", flush=True)
            del z, zf, gy, gx, slope, curv
            continue

        li, oi = li[ok_y], oi[ok_x]
        sel = np.ix_(ok_y, ok_x)
        zz, ss, cc = zf[sel], slope[sel], curv[sel]
        vv = valid[sel].astype(np.float64)
        idx = (li[:, None] * n_lon + oi[None, :]).ravel()

        def bsum(vals):
            return np.bincount(idx, weights=(vals * vv).ravel(), minlength=nbin)

        agg["n_px"] += np.bincount(idx, minlength=nbin).astype(np.float64)
        agg["n_valid"] += bsum(np.ones_like(zz, dtype=np.float64))
        agg["slope_sum"] += bsum(ss.astype(np.float64))
        agg["curv_sum"] += bsum(cc.astype(np.float64))
        agg["elev_sum"] += bsum(zz.astype(np.float64))
        agg["f10_n"] += bsum((ss > 10).astype(np.float64))
        agg["f15_n"] += bsum((ss > 15).astype(np.float64))
        agg["f25_n"] += bsum((ss > 25).astype(np.float64))
        agg["concave_n"] += bsum((cc < 0).astype(np.float64))

        vb = valid[sel]
        np.maximum.at(agg["slope_max"], idx, np.where(vb, ss, -np.inf).ravel())
        np.maximum.at(agg["elev_max"], idx, np.where(vb, zz, -np.inf).ravel())
        np.minimum.at(agg["elev_min"], idx, np.where(vb, zz, np.inf).ravel())

        print(f"  [{i}/{len(tiles)}] N{la}E{lo} {z.shape} binned, "
              f"{time.time() - t_all:.0f}s, rss {rss_mb()} MB", flush=True)
        del z, zf, gy, gx, slope, curv, zz, ss, cc, vv, vb, idx

    wall = round(time.time() - t_all, 1)
    nv = agg["n_valid"]
    with np.errstate(invalid="ignore", divide="ignore"):
        grids = {
            "slope_mean": np.where(nv > 0, agg["slope_sum"] / nv, np.nan),
            "slope_max": np.where(np.isfinite(agg["slope_max"]), agg["slope_max"], np.nan),
            "relief": np.where(np.isfinite(agg["elev_max"]) & np.isfinite(agg["elev_min"]),
                               agg["elev_max"] - agg["elev_min"], np.nan),
            "f10": np.where(nv > 0, agg["f10_n"] / nv, np.nan),
            "f15": np.where(nv > 0, agg["f15_n"] / nv, np.nan),
            "f25": np.where(nv > 0, agg["f25_n"] / nv, np.nan),
            "curv_mean": np.where(nv > 0, agg["curv_sum"] / nv, np.nan),
            "concave_frac": np.where(nv > 0, agg["concave_n"] / nv, np.nan),
            "elev_mean": np.where(nv > 0, agg["elev_sum"] / nv, np.nan),
            "land_frac": np.where(agg["n_px"] > 0, nv / agg["n_px"], np.nan),
        }
    grids = {k: v.reshape(n_lat, n_lon).astype(np.float32) for k, v in grids.items()}

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, lat=lat_c, lon=lon_c, **grids)

    # A cell counts as land for the summary if most of its pixels are above sea level.
    land = np.isfinite(grids["slope_mean"]) & (grids["land_frac"] > 0.5)
    meta = {
        "source": "Copernicus DEM GLO-30 via /vsicurl, anonymous",
        "licence": ("Copernicus DEM licence: modified-data attribution required; see "
                    "docs/brief.md 'Confidentiality terms'"),
        "tiles_tried": len(tiles), "tiles_found": found, "tiles_absent": missing,
        "grid": [int(n_lat), int(n_lon)], "cells_total": int(nbin),
        "cells_land": int(land.sum()),
        "pixels_binned": int(agg["n_px"].sum()),
        "slope_mean_median_land": round(float(np.nanmedian(grids["slope_mean"][land])), 2),
        "cells_slope_gt10": int((grids["slope_mean"][land] > 10).sum()),
        "cells_slope_gt15": int((grids["slope_mean"][land] > 15).sum()),
        "relief_max_m": round(float(np.nanmax(grids["relief"])), 1),
        "wall_s": wall, "peak_rss_mb": rss_mb(),
        "out": str(out), "out_mb": round(out.stat().st_size / 1e6, 2),
        "parked": "flow-accumulation TWI and slope length; see docs/notes.md",
    }
    # next to --out, so a scratch rebuild never overwrites the committed meta (R8-8)
    (pathlib.Path(out).parent / "terrain_meta.json").write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
