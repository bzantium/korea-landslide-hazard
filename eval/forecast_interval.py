"""E9b: the lead-time comparison on its agreed metric, with its interval and its one storm named.

`run_forecast.py` reports, per lead, the AUC inside each labelled window averaged two ways: weighted
by positives and unweighted. The plan review fixed the unweighted mean as the metric (P2-2), because
the window is the unit of independence and one storm (2022-08-08, central Korea) holds most of the
positives of the six windows that both archives cover. This script recomputes the per-window AUCs
on exactly those six windows, then reports for each comparison:

  * the unweighted and the positive-weighted mean AUC,
  * a paired bootstrap over windows of the unweighted difference (2,000 resamples; with six windows
    this is a coarse interval and is labelled as such),
  * every leave-one-window-out value, and the value with 2022-08-08 left out by name.

Rule fixed before the run (plan E9b): "Three days ahead" stays a single-storm case study unless the
unweighted and the leave-2022-08-08-out values both favour WeatherNext 2 at 3 days over ENS at 1 day.

Usage: python eval/forecast_interval.py --out results/raw/<tag>/forecast_interval.json
"""

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run_comparison import SEED, provenance, track  # noqa: E402
from run_forecast import frame_for  # noqa: E402

STORM = "2022-08-08"


def per_window_auc(df, score):
    out = {}
    for w, g in df.groupby("win_id"):
        y, s = g["y"].to_numpy(int), g[score].to_numpy(float)
        ok = np.isfinite(s)
        y, s = y[ok], s[ok]
        if 0 < y.sum() < len(y):
            out[w] = (float(roc_auc_score(y, s)), int(y.sum()))
    return out


def summarise(a, b, n=2000):
    """a, b: {win_id: (auc, positives)}; compared on the windows both score."""
    wins = sorted(set(a) & set(b))
    da = np.array([a[w][0] for w in wins])
    db = np.array([b[w][0] for w in wins])
    wt = np.array([a[w][1] for w in wins], dtype=float)
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(n):
        p = rng.integers(0, len(wins), len(wins))
        boots.append(da[p].mean() - db[p].mean())
    boots = np.array(boots)
    loo = {}
    for i, w in enumerate(wins):
        m = np.arange(len(wins)) != i
        loo[w] = float(da[m].mean() - db[m].mean())
    storm = next((w for w in wins if w.startswith(STORM)), None)
    return {
        "windows": wins, "n_windows": len(wins),
        "a_unweighted": float(da.mean()), "b_unweighted": float(db.mean()),
        "diff_unweighted": float(da.mean() - db.mean()),
        "a_weighted": float(np.average(da, weights=wt)),
        "b_weighted": float(np.average(db, weights=wt)),
        "diff_weighted": float(np.average(da, weights=wt) - np.average(db, weights=wt)),
        "boot_ci_unweighted": [float(np.percentile(boots, 2.5)),
                               float(np.percentile(boots, 97.5))],
        "boot_p_b_better": float((boots < 0).mean()),
        "boot_note": f"paired bootstrap over {len(wins)} windows; coarse at this n",
        "windows_a_better": int((da > db).sum()),
        "leave_one_out_diff": loo,
        "diff_without_storm": loo.get(storm),
        "storm_share_of_positives": (float(a[storm][1] / wt.sum()) if storm else None),
        "per_window": {w: {"a": float(a[w][0]), "b": float(b[w][0]), "positives": int(a[w][1])}
                       for w in wins},
    }


def main(argv=None):
    import time
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="labels/raw/positives.parquet")
    ap.add_argument("--terrain", default="results/features/terrain_0p1.npz")
    # UTC days, as in forecast_fgn.json and the lead-time figure: forecasts are initialised on UTC days
    ap.add_argument("--observed", default="results/features/windows_pardig_utc.parquet")
    ap.add_argument("--out", default="results/forecast_interval.json")
    a = ap.parse_args(argv)

    pos = pd.read_parquet(track(a.labels))
    pos["key"] = (pos["win_start"].astype(str) + "|" + pos["lat"].round(1).astype(str)
                  + "|" + pos["lon"].round(1).astype(str))
    ter = np.load(track(a.terrain))
    land_ok = np.isfinite(ter["slope_mean"]) & (ter["land_frac"] > 0.5)

    def land(df):
        ii = np.abs(df["lat"].to_numpy(float)[:, None] - ter["lat"][None, :]).argmin(1)
        jj = np.abs(df["lon"].to_numpy(float)[:, None] - ter["lon"][None, :]).argmin(1)
        return df[land_ok[ii, jj]].reset_index(drop=True)

    aucs = {}
    for src in ("fgn", "ifs_ens"):
        fc = np.load(track(f"results/features/forecast_{src}.npz"))
        for li, lead in enumerate(fc["leads"]):
            df = frame_for(fc, ter["lat"], ter["lon"], pos, li)
            df = land(df[np.isfinite(df["f_acc1d"])])
            aucs[f"{src}_{int(lead)}d"] = per_window_auc(df, "f_acc1d")

    # the six windows WeatherNext 2 covers; every comparison is restricted to them
    six = set(aucs["fgn_1d"])
    obs = pd.read_parquet(track(a.observed))
    obs = obs[obs["win_kind"] != "negative"].copy()
    obs["win_id"] = obs["win_start"].astype(str) + "_" + obs["win_end"].astype(str)
    obs["key"] = (obs["win_start"].astype(str) + "|" + obs["lat"].round(1).astype(str)
                  + "|" + obs["lon"].round(1).astype(str))
    obs["y"] = obs["key"].isin(set(pos["key"])).astype(int)
    obs = land(obs[obs["win_id"].isin(six)])
    pre = next(c.split("_w_")[0] for c in obs.columns if "_w_acc1d" in c)
    aucs["observed"] = per_window_auc(obs, f"{pre}_w_acc1d")
    aucs = {k: {w: v for w, v in d.items() if w in six} for k, d in aucs.items()}

    res = {"metric": "AUC inside each labelled window, ensemble-mean 24 h precipitation",
           "primary": "unweighted mean over windows (P2-2)",
           "windows_scored_by": {k: len(v) for k, v in aucs.items()},
           "comparisons": {}}
    for x, y_ in [("fgn_3d", "ifs_ens_1d"), ("fgn_1d", "ifs_ens_1d"), ("fgn_2d", "ifs_ens_2d"),
                  ("fgn_3d", "ifs_ens_3d"), ("observed", "fgn_3d"), ("observed", "ifs_ens_1d")]:
        res["comparisons"][f"{x}_minus_{y_}"] = summarise(aucs[x], aucs[y_])
    c = res["comparisons"]["fgn_3d_minus_ifs_ens_1d"]
    res["rule"] = {
        "text": "case study unless unweighted and leave-2022-08-08-out both favour WN2 3d",
        "unweighted_favours_wn2_3d": c["diff_unweighted"] > 0,
        "without_storm_favours_wn2_3d": (c["diff_without_storm"] or 0) > 0,
    }
    res["rule"]["verdict"] = ("general claim allowed"
                              if res["rule"]["unweighted_favours_wn2_3d"]
                              and res["rule"]["without_storm_favours_wn2_3d"]
                              else "single-storm case study")
    res["_meta"] = provenance(argv, t0)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("windows_scored_by", "rule")}, indent=1))
    for k, v in res["comparisons"].items():
        print(k, v["n_windows"], round(v["diff_unweighted"], 3), [round(x, 3) for x in
              v["boot_ci_unweighted"]], round(v["diff_weighted"], 3),
              None if v["diff_without_storm"] is None else round(v["diff_without_storm"], 3))


if __name__ == "__main__":
    main()
