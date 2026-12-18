"""M1/M2: turn daily rainfall into per-cell, per-window features, for any rainfall product.

Input is whatever `extract_*.py` wrote: an npz with acc1d_mm, peak1h_mm, peak3h_mm on a
(lat, lon, day) grid plus lat/lon/days coordinates. Products with no sub-daily information (ERA5
and IMERG daily) supply acc1d_mm only; the peak features are then absent rather than faked, and the
comparison is restricted to the features all arms share. That restriction is reported, not hidden.

Window features, each the maximum over the days of the window:
  w_acc1d   the window's wettest single day (mm)
  w_acc3d   the window's wettest 3-day run (mm)
  w_peak1h  the window's heaviest hour (mm/h), where available
  w_peak3h  the window's heaviest 3 hours (mm/h), where available
  w_total   total rainfall across the whole window (mm)
  w_ari7    LHASA v1's antecedent rainfall index, w_t = (t+1)^-2 over 7 days, max over the window

and for each of those, `*_pct`, the percentile of that cell's own June-September distribution of the
same statistic over the full 2016-2025 record. The percentile base uses all ten years even though
labels only cover five: it is a property of the cell's climate, it never touches a label, and more
history makes it stabler. Products are compared on percentiles as well as raw millimetres precisely
because a percentile cancels a product's mean bias and asks the sharper question: does this product
put the unusual rain in the right place at the right time?

Negative windows are built here too, by a rule fixed before any metric is computed:
  - take every June-September day in the label era (2021-2025) that lies in no labelled window
  - cut those runs into blocks of the median labelled window length, dropping remainders
    (the median over the 24 distinct windows is 3 days; over the 5,118 records it is 5,
    because the two biggest windows are long, and the block length follows the windows)
  - "all" negatives are every such block; "rain-matched" negatives are the subset whose Korea-wide
    maximum daily rainfall reaches the 10th percentile of the labelled windows' own maxima
The first set is easy and mostly dry, the second is the hard one. Both are reported, because the
choice moves the numbers more than the rainfall product does.

Usage: python rain/build_window_features.py --daily results/features/pardig_daily.npz \
         --labels labels/raw/kfs_15125006.parquet --tag pardig
"""

import argparse
import json
import pathlib

import numpy as np
import pandas as pd

MONSOON = (6, 9)  # inclusive month range for the percentile base
LABEL_YEARS = (2021, 2025)


def rolling_sum(a, w, axis=-1):
    """Rolling sum of width w along the last axis, aligned to the window's last element.

    NaN-aware (E4-1): a window that contains any missing day is NaN, and a missing day affects
    only the w windows that contain it. The earlier version ran np.cumsum over the raw array, so
    one missing day turned every later window into NaN (IMERG Early's acc3d was all NaN).
    """
    assert axis in (-1, a.ndim - 1)
    a = np.asarray(a, dtype=np.float64)
    miss = np.isnan(a)
    c = np.cumsum(np.where(miss, 0.0, a), axis=-1)
    m = np.cumsum(miss, axis=-1)
    pad = np.zeros(a.shape[:-1] + (1,), dtype=np.float64)
    c = np.concatenate([pad, c], axis=-1)
    m = np.concatenate([pad, m.astype(np.float64)], axis=-1)
    out = np.full(a.shape, np.nan)
    s = c[..., w:] - c[..., :-w]
    nmiss = m[..., w:] - m[..., :-w]
    s[nmiss > 0] = np.nan
    out[..., w - 1:] = s
    return out


def ari7(acc1d):
    """LHASA v1 antecedent rainfall index: sum_t acc1d[d-t] * (t+1)^-2, t = 0..6, weights summing to 1.

    Missing days (E4-1): NaN when day d itself is missing; a missing earlier day is left out and
    the remaining weights are rescaled to sum to 1, so a gap neither counts as zero rain (the
    earlier version, which lowered the index for a week after each gap) nor blanks a whole week.
    Products with no missing days get exactly the old values.
    """
    wts = np.array([(t + 1.0) ** -2 for t in range(7)], dtype=np.float64)
    wts /= wts.sum()
    num = np.zeros_like(acc1d, dtype=np.float64)
    den = np.zeros_like(acc1d, dtype=np.float64)
    n_ok = np.zeros(acc1d.shape, dtype=np.int64)
    for t, w in enumerate(wts):
        shifted = np.full_like(acc1d, np.nan, dtype=np.float64)
        if t == 0:
            shifted[...] = acc1d
        else:
            shifted[..., t:] = acc1d[..., :-t]
        ok = ~np.isnan(shifted)
        num += np.where(ok, shifted, 0.0) * w
        den += ok * w
        n_ok += ok
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(n_ok == 7, num, num / den)  # bit-identical to the plain sum when complete
    out[np.isnan(acc1d)] = np.nan
    out[..., :6] = np.nan
    return out


def pct_of_base(values, base):
    """Percentile of each value within `base` along the last axis, per cell. Both (cells, n).

    Missing base days are left out of the denominator and a missing value stays missing (E4-1).
    """
    out = np.full(values.shape, np.nan, dtype=np.float32)
    srt = np.sort(base, axis=-1)  # NaN sorts last
    n_ok = np.sum(~np.isnan(base), axis=-1)
    for i in range(values.shape[0]):
        n = int(n_ok[i])
        if n == 0:
            continue
        p = np.searchsorted(srt[i, :n], values[i], side="right") / n * 100.0
        p[np.isnan(values[i])] = np.nan
        out[i] = p
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--tag", required=True, help="product name, e.g. pardig / imerg_final / era5")
    ap.add_argument("--out-dir", default="results/features")
    ap.add_argument("--neg-lengths", default="median", choices=["median", "events"],
                    help="median: every negative block is the median event length (3 days), the "
                         "original rule. events: block lengths are drawn from the 24 event "
                         "windows' own lengths (E13b), so negatives are as long as events are")
    ap.add_argument("--seed", type=int, default=20261217)
    a = ap.parse_args(argv)

    z = np.load(a.daily, allow_pickle=False)
    days = pd.to_datetime(pd.Series(z["days"].astype(str))).values.astype("datetime64[D]")
    lat, lon = z["lat"], z["lon"]
    n_lat, n_lon, n_day = z["acc1d_mm"].shape
    assert n_day == days.size

    stats = {"acc1d": z["acc1d_mm"]}
    for k_in, k_out in (("peak1h_mm", "peak1h"), ("peak3h_mm", "peak3h")):
        if k_in in z.files:
            stats[k_out] = z[k_in]
    have_subdaily = "peak1h" in stats

    cells = n_lat * n_lon
    flat = {k: v.reshape(cells, n_day).astype(np.float64) for k, v in stats.items()}
    flat["acc3d"] = rolling_sum(flat["acc1d"], 3)
    flat["ari7"] = ari7(flat["acc1d"])

    months = pd.DatetimeIndex(days).month.values
    base_mask = (months >= MONSOON[0]) & (months <= MONSOON[1])
    years = pd.DatetimeIndex(days).year.values

    # ---- windows -----------------------------------------------------------------
    lab = pd.read_parquet(a.labels, columns=["win_start", "win_end", "win_kind"])
    wins = (lab.dropna(subset=["win_start"])
               .groupby(["win_start", "win_end", "win_kind"]).size()
               .reset_index(name="n_landslides")
               .sort_values("win_start"))
    pos_windows = [(np.datetime64(r.win_start), np.datetime64(r.win_end), r.win_kind,
                    int(r.n_landslides)) for r in wins.itertuples()]
    med_len = int(np.median([(e - s).astype(int) + 1 for s, e, _, _ in pos_windows]))

    labelled_days = np.zeros(n_day, dtype=bool)
    for s, e, _, _ in pos_windows:
        labelled_days |= (days >= s) & (days <= e)

    era = (years >= LABEL_YEARS[0]) & (years <= LABEL_YEARS[1])
    free = base_mask & era & ~labelled_days
    neg_windows = []
    if a.neg_lengths == "median":
        run = []
        for i in range(n_day):
            if free[i]:
                run.append(i)
            else:
                run = []
            if len(run) == med_len:
                neg_windows.append((days[run[0]], days[run[-1]], "negative", 0))
                run = []
    else:
        # Walk the calendar, not this product's day index, so every product gets the same blocks
        # whatever days its file happens to hold. Each block's length is drawn from the event
        # windows' lengths; a run of free days too short for the drawn length is dropped, and the
        # drawn length carries over to the next run, so long blocks are not silently replaced by
        # short ones. The realised lengths are written to the meta file.
        ev_len = np.array([(e - s).astype(int) + 1 for s, e, _, _ in pos_windows])
        rng = np.random.default_rng(a.seed)
        cal = np.arange(np.datetime64(f"{LABEL_YEARS[0]}-01-01"),
                        np.datetime64(f"{LABEL_YEARS[1] + 1}-01-01"))
        cal_m = pd.DatetimeIndex(cal).month.values
        lab_cal = np.zeros(cal.size, dtype=bool)
        for s, e, _, _ in pos_windows:
            lab_cal |= (cal >= s) & (cal <= e)
        free_cal = (cal_m >= MONSOON[0]) & (cal_m <= MONSOON[1]) & ~lab_cal
        want = int(rng.choice(ev_len))
        run = []
        for i in range(cal.size):
            if free_cal[i]:
                run.append(i)
            else:
                run = []
            if len(run) == want:
                neg_windows.append((cal[run[0]], cal[run[-1]], "negative", 0))
                run = []
                want = int(rng.choice(ev_len))

    def window_features(s, e):
        sel = np.where((days >= s) & (days <= e))[0]
        f = {}
        for k, v in flat.items():
            f[f"w_{k}"] = np.nanmax(v[:, sel], axis=1)
        # a missing day adds nothing to the total; it is the only feature that treats a gap as
        # zero, and the only gap inside a labelled window is IMERG Early's 2023-07-18
        f["w_total"] = np.nansum(flat["acc1d"][:, sel], axis=1)
        return f, sel

    rows, feat_names = [], None
    all_windows = pos_windows + neg_windows
    for s, e, kind, n_ls in all_windows:
        f, sel = window_features(s, e)
        if feat_names is None:
            feat_names = sorted(f)
        rows.append((s, e, kind, n_ls, len(sel), f))

    # ---- percentiles, against each cell's own Jun-Sep climatology -----------------
    pct = {}
    for k in feat_names:
        src = k[2:]  # w_acc1d -> acc1d ; w_total has no daily analogue, use acc1d
        base_key = "acc1d" if src == "total" else src
        base = flat[base_key][:, base_mask]
        vals = np.stack([r[5][k] for r in rows], axis=1)
        pct[k] = pct_of_base(vals, base)

    recs = []
    for j, (s, e, kind, n_ls, ndays, f) in enumerate(rows):
        for c in range(cells):
            rec = {"win_start": str(s), "win_end": str(e), "win_kind": kind,
                   "win_landslides": n_ls, "win_days": ndays,
                   "cell": c, "lat": float(lat[c // n_lon]), "lon": float(lon[c % n_lon])}
            for k in feat_names:
                rec[f"{a.tag}_{k}"] = float(f[k][c])
                rec[f"{a.tag}_{k}_pct"] = float(pct[k][c, j])
            recs.append(rec)
    df = pd.DataFrame.from_records(recs)
    # E4-1: a feature that is all missing or constant means a feature bug, not a product property
    for col in df.columns:
        if col.startswith(f"{a.tag}_w_"):
            v = df[col]
            assert v.notna().any(), f"{col} is all NaN"
            assert v.nunique(dropna=True) > 1, f"{col} is constant"

    out_dir = pathlib.Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pq = out_dir / f"windows_{a.tag}.parquet"
    df.to_parquet(pq, index=False)

    meta = {
        "product": a.tag, "daily_input": a.daily, "has_subdaily": bool(have_subdaily),
        "features": feat_names,
        "cells": int(cells), "grid": [int(n_lat), int(n_lon)],
        "positive_windows": len(pos_windows), "negative_windows": len(neg_windows),
        "negative_window_len_days": (med_len if a.neg_lengths == "median" else
                                     {int(k): int(v) for k, v in zip(*np.unique(
                                         [r[4] for r in rows if r[2] == "negative"],
                                         return_counts=True))}),
        "event_window_len_days": {int(k): int(v) for k, v in zip(*np.unique(
            [(e - s).astype(int) + 1 for s, e, _, _ in pos_windows], return_counts=True))},
        "negative_rule": ("Jun-Sep days in 2021-2025 outside every labelled window, cut into "
                          + (f"{med_len}-day blocks; remainders dropped" if a.neg_lengths ==
                             "median" else "blocks whose lengths are drawn from the event "
                             f"windows' lengths (seed {a.seed}); remainders dropped")),
        "percentile_base": f"Jun-Sep {days[0]}..{days[-1]}, {int(base_mask.sum())} days per cell",
        "rows": int(df.shape[0]), "out": str(pq),
        "out_mb": round(pq.stat().st_size / 1e6, 1),
    }
    (out_dir / f"windows_{a.tag}_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
