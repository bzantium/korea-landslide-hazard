"""M4: forecast rainfall at 1, 2 and 3 days of lead, for the same cells and the same windows.

The rest of this repo swaps one *observed* rainfall product for another. This asks the question a
warning system actually faces: how much of the detection survives when the rain has not fallen yet?

Two open archives, both read anonymously from WeatherBench2:

  fgn       WeatherNext 2 (Google DeepMind), 2022 only, 64 samples, 6-hourly initialisations,
            `total_precipitation_24hr`. CC BY 4.0. Covers the 6 windows in 2022.
  ifs_ens   ECMWF ENS, 2016-2024, 50 members, 00 and 12 UTC initialisations. TIGGE terms:
            **research and education only**, which is stated in the post and in the README.
            Covers 22 of the 24 windows.

Both are chunked [1, all members, 1, 721, 1440]: one chunk is every member of one initialisation
at one lead, 207 MB for ENS and 266 MB for WeatherNext 2 once decompressed. So the cost is set by
how many (initialisation, lead) pairs are touched, not by how small the Korea box is. Each chunk is
therefore read once, reduced to the Korea box immediately, and dropped; members are never held.

What is computed, per cell, per window, per lead:
  f_acc1d       ensemble mean of the 24 h accumulation, maximum over the window's days
  f_p20, f_p50  ensemble probability of exceeding 20 mm and 50 mm in 24 h, max over the window
Percentiles against each product's own climatology are deliberately NOT computed: a forecast
archive of one year (WeatherNext 2) has no climatology worth the name, and borrowing PARDIG's
would compare a forecast against another product's distribution. The post says so rather than
inventing a percentile.

A real-time version of this is not possible for the owner in any case: WeatherNext's real-time
terms list Korea among restricted countries. This is a backtest on an open archive, and the post
says that too.

Usage: python rain/extract_forecast.py --source ifs_ens --leads 1,2,3
"""

import argparse
import json
import pathlib
import time

import numpy as np
import pandas as pd
import xarray as xr

SOURCES = {
    "fgn": {
        "url": "gs://weatherbench2/datasets/fgn/2022-1440x721.zarr",
        "var": "total_precipitation_24hr",
        "member_dim": "sample",
        "lat": "lat", "lon": "lon",
        "licence": "CC BY 4.0",
        "what": "WeatherNext 2 (Google DeepMind), 64 samples",
        "to_mm": 1000.0,          # metres, like every other precipitation field here
    },
    "ifs_ens": {
        "url": "gs://weatherbench2/datasets/ifs_ens/2016-2024-1440x721.zarr",
        "var": "total_precipitation_24hr",
        "member_dim": "number",
        "lat": "latitude", "lon": "longitude",
        "licence": "TIGGE terms: research and education only",
        "what": "ECMWF ENS, 50 members",
        "to_mm": 1000.0,
    },
}
THRESH_MM = (20.0, 50.0)


def korea_idx(ds, cfg, lat_t, lon_t):
    """Nearest index on the forecast grid for each PARDIG cell centre."""
    la = ds[cfg["lat"]].values
    lo = ds[cfg["lon"]].values
    lo360 = np.where(lon_t < 0, lon_t + 360, lon_t)
    use = lo360 if lo.max() > 180 else lon_t
    ii = np.abs(lat_t[:, None] - la[None, :]).argmin(axis=1)
    jj = np.abs(use[:, None] - lo[None, :]).argmin(axis=1)
    assert np.abs(la[ii] - lat_t).max() < 0.2, "latitude match too far"
    return ii, jj


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="ifs_ens", choices=sorted(SOURCES))
    ap.add_argument("--leads", default="1,2,3", help="forecast lead in days")
    ap.add_argument("--labels", default="labels/raw/kfs_15125006.parquet")
    ap.add_argument("--grid", default="results/features/pardig_daily.npz")
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit-reads", type=int, default=0, help="stop early, for a cost probe")
    a = ap.parse_args(argv)
    cfg = SOURCES[a.source]
    leads = [int(x) for x in a.leads.split(",")]
    out = pathlib.Path(a.out or f"results/features/forecast_{a.source}.npz")

    g = np.load(a.grid)
    lat_t, lon_t = g["lat"], g["lon"]

    lab = pd.read_parquet(a.labels)
    wins = (lab.groupby(["win_start", "win_end"]).size().reset_index(name="n")
            .sort_values("win_start"))
    t0 = time.time()
    ds = xr.open_zarr(cfg["url"], storage_options={"token": "anon"}, consolidated=True,
                      decode_timedelta=True)
    v = ds[cfg["var"]]
    ii, jj = korea_idx(ds, cfg, lat_t, lon_t)
    init = pd.DatetimeIndex(ds["time"].values)
    print(f"{a.source}: opened in {time.time() - t0:.1f}s, inits {init[0]} .. {init[-1]}",
          flush=True)

    nw, nlat, nlon, nl = len(wins), len(lat_t), len(lon_t), len(leads)
    acc = np.full((nw, nlat, nlon, nl), np.nan, dtype=np.float32)
    pex = np.full((nw, nlat, nlon, nl, len(THRESH_MM)), np.nan, dtype=np.float32)
    reads = 0
    covered, skipped = [], []

    for wi, r in enumerate(wins.itertuples()):
        days = pd.date_range(r.win_start, r.win_end, freq="D")
        got_any = False
        for li, lead in enumerate(leads):
            best_a = np.full((nlat, nlon), np.nan, dtype=np.float32)
            best_p = np.full((nlat, nlon, len(THRESH_MM)), np.nan, dtype=np.float32)
            for d in days:
                # total_precipitation_24hr at prediction_timedelta S is the 24 hours ENDING at
                # init + S. UTC day D runs to D + 1 day, so covering it from an initialisation L
                # days before D needs step L + 1, not L. Using step L silently forecast day D-1
                # and made skill rise with lead, which is how the error announced itself: at
                # init D-1 the 1-day step correlated 0.92 with the observed D-1 field and 0.02
                # with D, while the 2-day step correlated 0.89 with D.
                t_init = pd.Timestamp(d) - pd.Timedelta(days=lead)
                if t_init not in init:
                    continue
                step = pd.Timedelta(days=lead + 1)
                if step not in pd.TimedeltaIndex(ds["prediction_timedelta"].values):
                    continue
                if a.limit_reads and reads >= a.limit_reads:
                    break
                sel = v.sel(time=t_init, prediction_timedelta=step)
                arr = np.asarray(sel.values) * cfg["to_mm"]      # (members, lat, lon)
                reads += 1
                box = arr[:, ii[:, None], jj[None, :]]           # (members, nlat, nlon)
                m = np.nanmean(box, axis=0).astype(np.float32)
                best_a = np.fmax(best_a, m)
                for ti, th in enumerate(THRESH_MM):
                    p = np.nanmean(box > th, axis=0).astype(np.float32)
                    best_p[..., ti] = np.fmax(best_p[..., ti], p)
                got_any = True
                if reads % 10 == 0:
                    print(f"  {reads} chunk reads, {time.time() - t0:.0f}s, window {wi + 1}/{nw}",
                          flush=True)
            acc[wi, :, :, li] = best_a
            pex[wi, :, :, li] = best_p
        (covered if got_any else skipped).append(str(pd.Timestamp(r.win_start).date()))

    meta = {
        "source": a.source, "what": cfg["what"], "url": cfg["url"], "licence": cfg["licence"],
        "var": cfg["var"], "leads_days": leads, "thresholds_mm": list(THRESH_MM),
        "windows_total": int(nw), "windows_covered": len(covered), "windows_skipped": skipped,
        "chunk_reads": reads, "wall_s": round(time.time() - t0, 1),
        "note": ("ensemble mean and exceedance probability only; no percentile against a forecast "
                 "climatology, because one year of WeatherNext 2 is not a climatology and "
                 "borrowing PARDIG's would compare a forecast against another product's "
                 "distribution"),
        "realtime": ("not possible for this owner: WeatherNext real-time terms list Korea among "
                     "restricted countries. This is a backtest on an open archive."),
        "cost_usd": 0.0,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, acc1d_mean_mm=acc, p_exceed=pex, lat=lat_t, lon=lon_t,
                        leads=np.array(leads), thresholds=np.array(THRESH_MM),
                        win_start=np.asarray(wins["win_start"].astype(str), dtype="U10"),
                        win_end=np.asarray(wins["win_end"].astype(str), dtype="U10"))
    meta["out"] = str(out)
    meta["out_mb"] = round(out.stat().st_size / 1e6, 2)
    pathlib.Path(str(out).replace(".npz", "_meta.json")).write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))
    return meta


if __name__ == "__main__":
    main()
