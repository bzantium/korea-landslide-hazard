"""M1: daily rainfall statistics for every PARDIG cell over the Korea box, 2016-2025.

Reads the rechunked PARDIG timeseries store, which holds one chunk per 5 x 5 cell tile covering the
whole 10-year record, so a tile read returns 25 cells x 350,657 timesteps in one go. For each cell
and each KST calendar day it writes:

  acc1d_mm   total rainfall in the day
  peak1h_mm  the day's heaviest 1 h (max over rolling 4-step means, as mm/h)
  peak3h_mm  the day's heaviest 3 h (max over rolling 12-step means, as mm/h)

Everything downstream (3-day accumulations, window features, percentiles) is derived from this
array, so the expensive read happens exactly once.

Conventions pinned here and used everywhere else:
  - PARDIG `precipitation` is in m/h; multiply by 1000 for mm/h. A 15-minute step is 0.25 h.
  - PARDIG latitude runs south-up (-90 to 90) and longitude 0-360. Every other source in this
    project is north-up and -180..180.
  - A KST day D is [D-1 15:00 UTC, D 14:45 UTC]. We shift the time axis by +9 h and group by date.

Usage: python rain/extract_pardig.py [--out results/features/pardig_daily.npz] [--limit-tiles N]
"""

import argparse
import json
import pathlib
import time

import numpy as np
import xarray as xr

STORE = "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr"
# Korea box, inclusive, on the 0.1 deg grid.
LAT0, LAT1 = 33.0, 38.7
LON0, LON1 = 125.5, 129.8
MM_PER_M = 1000.0
STEP_H = 0.25
CAP_MM_H = 75.0  # PARDIG's documented deterministic cap, for a sanity assertion


def tile_bounds(lo, hi, step=0.5):
    """Half-degree tile edges covering [lo, hi]."""
    a = np.floor(lo / step) * step
    b = np.ceil(hi / step) * step
    return np.round(np.arange(a, b + 1e-9, step), 6)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/features/pardig_daily.npz")
    ap.add_argument("--limit-tiles", type=int, default=0, help="for a smoke test")
    ap.add_argument("--day-convention", default="kst", choices=["kst", "utc"],
                    help="kst for the Korean label arm, utc to match IMERG's daily product")
    a = ap.parse_args(argv)

    t_open = time.time()
    ds = xr.open_zarr(STORE, storage_options={"token": "anon"}, consolidated=True)
    open_s = round(time.time() - t_open, 2)
    var = ds["precipitation"]

    # Day index, computed once off the store's own time coordinate.
    # Two conventions are supported on purpose. The Korean records and every Korean threshold in
    # the literature use KST days, so that is the default. But IMERG's daily product is a UTC day
    # and cannot be re-cut, so comparing PARDIG against IMERG on KST days would confound the
    # rainfall product with a nine-hour shift. Running this script twice costs two minutes and
    # removes that confound, so each comparison is made on its own matched convention.
    t_utc = ds["time"].values
    shift = np.timedelta64(9 if a.day_convention == "kst" else 0, "h")
    day = (t_utc + shift).astype("datetime64[D]")
    days, day_idx = np.unique(day, return_inverse=True)
    n_days = days.size

    lats = ds["latitude"].values
    lons = ds["longitude"].values
    # PARDIG longitude is 0-360; the Korea box needs no wrap.
    lat_sel = np.where((lats >= LAT0 - 1e-9) & (lats <= LAT1 + 1e-9))[0]
    lon_sel = np.where((lons >= LON0 - 1e-9) & (lons <= LON1 + 1e-9))[0]
    cell_lat = lats[lat_sel]
    cell_lon = lons[lon_sel]
    n_lat, n_lon = cell_lat.size, cell_lon.size

    acc = np.zeros((n_lat, n_lon, n_days), dtype=np.float32)
    p1h = np.zeros((n_lat, n_lon, n_days), dtype=np.float32)
    p3h = np.zeros((n_lat, n_lon, n_days), dtype=np.float32)

    # Tiles are index blocks, not coordinate ranges. The store's coordinates are not exactly on
    # the nominal 0.1 deg values (its first Korea longitude reads 125.49999999999999), so selecting
    # a tile with slice(126.0, 126.5) silently drops the cell at 125.99999999 and leaves a stripe of
    # empty columns. Indices cannot miss, and aligning the blocks to multiples of 5 keeps one read
    # to one stored chunk.
    def blocks(sel):
        lo_i, hi_i = int(sel[0]), int(sel[-1]) + 1
        start = lo_i - (lo_i % 5)
        return [(max(lo_i, b), min(hi_i, b + 5)) for b in range(start, hi_i, 5)]

    lat_blocks = blocks(lat_sel)
    lon_blocks = blocks(lon_sel)
    tiles = [(lb, ob) for lb in lat_blocks for ob in lon_blocks]
    if a.limit_tiles:
        tiles = tiles[: a.limit_tiles]

    print(f"store opened in {open_s}s; {n_lat}x{n_lon} cells, {n_days} days, {len(tiles)} tiles",
          flush=True)

    t0 = time.time()
    mb = 0.0
    peak_mm_h = 0.0
    for i, ((la0, la1), (lo0, lo1)) in enumerate(tiles, 1):
        sub = var.isel(latitude=slice(la0, la1), longitude=slice(lo0, lo1))
        if sub.sizes["latitude"] == 0 or sub.sizes["longitude"] == 0:
            continue
        arr = sub.values  # (time, lat, lon) in m/h
        mb += arr.nbytes / 1e6
        arr = arr.astype(np.float32) * MM_PER_M  # mm/h
        np.nan_to_num(arr, copy=False)
        peak_mm_h = max(peak_mm_h, float(arr.max()))

        # Rolling means over the time axis, in mm/h, then per-day maxima.
        c = np.cumsum(arr, axis=0, dtype=np.float32)

        def rolling_max_per_day(width):
            # mean of each `width`-step window, aligned to the window's last step
            s = c[width - 1:] - np.concatenate(
                [np.zeros((1,) + c.shape[1:], dtype=np.float32), c[: -width]], axis=0
            )
            m = s / width
            idx = day_idx[width - 1:]
            out = np.zeros((n_days,) + m.shape[1:], dtype=np.float32)
            np.maximum.at(out, idx, m)
            return out

        acc_t = np.zeros((n_days,) + arr.shape[1:], dtype=np.float32)
        np.add.at(acc_t, day_idx, arr * STEP_H)  # mm
        p1_t = rolling_max_per_day(4)
        p3_t = rolling_max_per_day(12)

        la_i = np.arange(la0, la1) - int(lat_sel[0])
        lo_i = np.arange(lo0, lo1) - int(lon_sel[0])
        assert la_i.min() >= 0 and la_i.max() < n_lat, "tile fell outside the allocated box"
        assert lo_i.min() >= 0 and lo_i.max() < n_lon, "tile fell outside the allocated box"
        assert np.allclose(cell_lat[la_i], sub["latitude"].values), "latitude index mismatch"
        assert np.allclose(cell_lon[lo_i], sub["longitude"].values), "longitude index mismatch"
        acc[np.ix_(la_i, lo_i)] = np.transpose(acc_t, (1, 2, 0))
        p1h[np.ix_(la_i, lo_i)] = np.transpose(p1_t, (1, 2, 0))
        p3h[np.ix_(la_i, lo_i)] = np.transpose(p3_t, (1, 2, 0))

        if i % 10 == 0 or i == len(tiles):
            el = time.time() - t0
            print(f"  tile {i}/{len(tiles)}  {el:.0f}s  {mb:.0f} MB decoded", flush=True)

    wall = round(time.time() - t0, 1)
    assert peak_mm_h <= CAP_MM_H + 1e-3, f"peak {peak_mm_h} mm/h exceeds PARDIG's documented cap"

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out,
        acc1d_mm=acc, peak1h_mm=p1h, peak3h_mm=p3h,
        lat=cell_lat, lon=cell_lon, days=days.astype("datetime64[D]").astype(str),
    )
    n_empty = int((acc.sum(axis=2) == 0).sum())
    assert n_empty == 0, (f"{n_empty} cells are entirely zero over 10 years, which means a tile "
                          "was never written; check the index blocks")

    meta = {
        "store": STORE, "open_s": open_s, "wall_s": wall, "mb_decoded": round(mb, 1),
        "cells": [int(n_lat), int(n_lon)], "days": int(n_days),
        "day_first": str(days[0]), "day_last": str(days[-1]),
        "peak_mm_h_seen": round(peak_mm_h, 2), "cap_mm_h": CAP_MM_H,
        "tiles": len(tiles), "out": str(out), "out_mb": round(out.stat().st_size / 1e6, 1),
        "day_convention": a.day_convention,
        "convention": ("KST day = [D-1 15:00 UTC, D 14:45 UTC]" if a.day_convention == "kst"
                       else "UTC calendar day") + "; precipitation m/h x 1000 = mm/h",
    }
    pathlib.Path("results/features").mkdir(parents=True, exist_ok=True)
    pathlib.Path(str(out).replace(".npz", "_meta.json")).write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
