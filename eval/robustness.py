"""E1c and E5c: how much the swap moves when one storm is left out or the folds are dealt again,
and the interval on the within-storm differences.

E1c, for one primary row (products, negative set):
  jackknife  the window-view out-of-fold scores from run_comparison's seed are kept; each of the
             event windows that hold a landslide is dropped from the scored set in turn (no refit:
             the dropped window's own scores never saw it in training), and the point difference
             PARDIG minus the other product is recomputed for det@1/2/5% and PR-AUC.
  seeds      both products are refit with 5 other fold-dealing seeds; the point difference is
             recomputed on the full scored set.
  Rule, fixed in docs/plan.md before the run: if any jackknife or seed value takes a difference
  whose interval excludes zero (in the run tag's comparison file) to zero or below, the "every
  metric" wording changes and goes to the owner. `rule` in the output records the check.

E5c (--within-storm): paired bootstrap over event windows, 2,000 resamples, of PARDIG minus the
  other product's unweighted mean within-window AUC and within-block AUC; the positive-weighted
  mean beside it. Each resample draws event windows with replacement and takes every group
  (window, or window x half-degree block) of the drawn windows as many times as it was drawn.

E4-2 (with --within-storm): the same bootstrap on each score's own unweighted mean in-group AUC
  minus 0.5, for both products, the terrain-only model (no rainfall) and the unfitted LHASA v1
  rule, and on each product minus terrain-only, so "weak" has a reference point.

E4-3 (--temporal): the temporal view (train on windows before 2024, score 2024-2025): paired
  bootstrap over the test windows of PARDIG minus the other product, and the leave-one-event-
  window-out range of the point difference, for det@1/2/5% and PR-AUC.

Usage: python eval/robustness.py --products pardig_utc,imerg_final --negatives all \
         --compare results/raw/<tag>/imerg_final_all.json --out results/raw/<tag>/robust_x.json \
         [--within-storm]
"""

import argparse
import json
import pathlib
import sys
import time

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run_comparison import (SEED, TERRAIN_KEYS, _Ranked, build_table,  # noqa: E402
                            fit_predict, paired_bootstrap, provenance)

FOLD_SEEDS = [SEED + k for k in range(1, 6)]
KEYS = ["detection@1%", "detection@2%", "detection@5%", "pr_auc"]


def group_aucs(df, s, group):
    """Per-group ROC-AUC inside event windows, as run_comparison.within_window computes it."""
    y = df["y"].to_numpy(dtype=int)
    mask = np.isfinite(s) & (df["win_kind"].to_numpy() != "negative")
    g = df[group].to_numpy()
    win = df["win_id"].to_numpy()
    out = {}
    for gid in np.unique(g[mask]):
        m = mask & (g == gid)
        yy = y[m]
        if yy.sum() == 0 or yy.sum() == len(yy):
            continue
        out[gid] = (win[m][0], int(yy.sum()), float(roc_auc_score(yy, s[m])))
    return out


def within_storm_interval(df, sa, sb, group, n=2000):
    ga, gb = group_aucs(df, sa, group), group_aucs(df, sb, group)
    assert ga.keys() == gb.keys()
    gids = sorted(ga)
    wins = sorted({ga[g][0] for g in gids})
    wcode = np.array([wins.index(ga[g][0]) for g in gids])
    pos = np.array([ga[g][1] for g in gids], dtype=float)
    a = np.array([ga[g][2] for g in gids])
    b = np.array([gb[g][2] for g in gids])

    def stats(cnt_per_group):
        w = cnt_per_group
        return {"unweighted": float(np.sum(w * (a - b)) / w.sum()),
                "weighted": float(np.sum(w * pos * (a - b)) / np.sum(w * pos))}

    point = stats(np.ones(len(gids)))
    rng = np.random.default_rng(SEED)
    draws = {"unweighted": [], "weighted": []}
    for _ in range(n):
        cnt = np.bincount(rng.choice(len(wins), size=len(wins), replace=True),
                          minlength=len(wins)).astype(float)
        cg = cnt[wcode]
        if cg.sum() == 0:
            continue
        st = stats(cg)
        for k in draws:
            draws[k].append(st[k])
    out = {"group": group, "groups": len(gids), "event_windows": len(wins),
           "a_mean_unweighted": float(a.mean()), "b_mean_unweighted": float(b.mean()),
           "a_mean_weighted": float(np.average(a, weights=pos)),
           "b_mean_weighted": float(np.average(b, weights=pos)), "n_boot": len(draws["unweighted"])}
    for k, d in draws.items():
        d = np.array(d)
        lo, hi = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
        out[k] = {"point_diff": point[k], "ci_lo": lo, "ci_hi": hi,
                  "excludes_zero": bool(lo > 0 or hi < 0), "p_b_better": float((d < 0).mean())}
    return out


def level_interval(df, s, group, ref=0.5, n=2000):
    """Unweighted mean in-group AUC of one score minus `ref`, with a bootstrap over event windows."""
    ga = group_aucs(df, s, group)
    gids = sorted(ga)
    wins = sorted({ga[g][0] for g in gids})
    wcode = np.array([wins.index(ga[g][0]) for g in gids])
    a = np.array([ga[g][2] for g in gids])
    rng = np.random.default_rng(SEED)
    d = []
    for _ in range(n):
        cnt = np.bincount(rng.choice(len(wins), size=len(wins), replace=True),
                          minlength=len(wins)).astype(float)[wcode]
        if cnt.sum():
            d.append(float(np.sum(cnt * a) / cnt.sum()) - ref)
    lo, hi = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
    return {"group": group, "groups": len(gids), "event_windows": len(wins), "ref": ref,
            "auc_mean": float(a.mean()), "auc_median": float(np.median(a)),
            "share_at_or_below_ref": float((a <= ref).mean()),
            "point_minus_ref": float(a.mean() - ref), "ci_lo": lo, "ci_hi": hi,
            "excludes_zero": bool(lo > 0 or hi < 0), "n_boot": len(d)}


def temporal_interval(df, sa, sb):
    """E4-3: the temporal view's difference, bootstrapped over its test windows, plus LOWO."""
    ok = np.isfinite(sa) & np.isfinite(sb)
    sub = df.loc[ok].reset_index(drop=True)
    a, b = sa[ok], sb[ok]
    y = sub["y"].to_numpy(dtype=int)
    boot = paired_bootstrap(sub, a, b)
    win = sub["win_id"].to_numpy()
    ev = sorted(sub.loc[sub["y"] == 1, "win_id"].unique())
    ra, rb = _Ranked(a, y), _Ranked(b, y)
    lowo = {}
    for w in ev:
        wt = (win != w).astype(float)
        ma, mb = ra.metrics(wt), rb.metrics(wt)
        lowo[w] = {k: ma[k] - mb[k] for k in KEYS}
        lowo[w]["positives_dropped"] = int(y[win == w].sum())
    rng_ = {}
    for k in KEYS:
        v = {w: lowo[w][k] for w in ev}
        lo, hi = min(v, key=v.get), max(v, key=v.get)
        rng_[k] = {"point_diff": boot["metrics"][k]["point_diff"],
                   "a": boot["metrics"][k]["a"], "b": boot["metrics"][k]["b"],
                   "ci_lo": boot["metrics"][k]["ci_lo"], "ci_hi": boot["metrics"][k]["ci_hi"],
                   "excludes_zero": boot["metrics"][k]["excludes_zero"],
                   "lowo_min": v[lo], "lowo_min_window": lo,
                   "lowo_max": v[hi], "lowo_max_window": hi}
    return {"test_rows": int(len(sub)), "test_positives": int(y.sum()),
            "test_windows": int(sub["win_id"].nunique()), "test_event_windows": len(ev),
            "positives_per_event_window": {w: lowo[w]["positives_dropped"] for w in ev},
            "n_boot": boot["n_boot"], "metrics": rng_, "lowo": lowo}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--products", default="pardig_utc,imerg_final")
    ap.add_argument("--labels", default="labels/raw/positives.parquet")
    ap.add_argument("--terrain", default="results/features/terrain_0p1.npz")
    ap.add_argument("--feature-dir", default="results/features")
    ap.add_argument("--negatives", default="all", choices=["all", "rain_matched"])
    ap.add_argument("--match-on", default="ref")
    ap.add_argument("--compare", required=True,
                    help="the run tag's run_comparison output for the same row: its intervals "
                         "decide which differences the rule applies to, and its point "
                         "differences must equal the seed-SEED refit here")
    ap.add_argument("--within-storm", action="store_true", help="also run E5c and E4-2")
    ap.add_argument("--temporal", action="store_true", help="also run E4-3")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    t0 = time.time()

    products = [p for p in a.products.split(",") if p]
    ta, tb = products
    df, shared, _ = build_table(products, a.feature_dir, a.labels, a.terrain, a.negatives,
                                a.match_on)
    y = df["y"].to_numpy(dtype=int)

    def scores(seed):
        return {t: fit_predict(df, [f"{t}_{f}" for f in shared] + TERRAIN_KEYS, "window",
                               seed=seed) for t in products}

    def diff(sa, sb, w):
        ok = np.isfinite(sa) & np.isfinite(sb)
        ra, rb = _Ranked(sa[ok], y[ok]), _Ranked(sb[ok], y[ok])
        ma, mb = ra.metrics(w[ok]), rb.metrics(w[ok])
        return {k: ma[k] - mb[k] for k in KEYS}

    base = scores(SEED)
    ones = np.ones(len(df))
    full = diff(base[ta], base[tb], ones)

    cmp_ = json.loads(pathlib.Path(a.compare).read_text(encoding="utf-8"))
    ref = cmp_["paired_bootstrap_window_view"][f"{ta}_minus_{tb}"]["metrics"]
    for k in KEYS:
        assert abs(ref[k]["point_diff"] - full[k]) < 1e-9, (k, ref[k]["point_diff"], full[k])

    # jackknife over event windows that hold a landslide
    win = df["win_id"].to_numpy()
    ev = sorted(df.loc[df["y"] == 1, "win_id"].unique())
    jack = {}
    for w in ev:
        wt = (win != w).astype(float)
        jack[w] = diff(base[ta], base[tb], wt)
        jack[w]["positives_dropped"] = int(y[win == w].sum())

    seeds = {}
    for sd in FOLD_SEEDS:
        sc = scores(sd)
        seeds[str(sd)] = diff(sc[ta], sc[tb], ones)

    summary, rule = {}, {"applies_to": [], "violations": []}
    for k in KEYS:
        jv = {w: jack[w][k] for w in ev}
        sv = {sd: seeds[sd][k] for sd in seeds}
        jmin, jmax = min(jv, key=jv.get), max(jv, key=jv.get)
        smin, smax = min(sv, key=sv.get), max(sv, key=sv.get)
        summary[k] = {"full": full[k], "ci_lo": ref[k]["ci_lo"], "ci_hi": ref[k]["ci_hi"],
                      "excludes_zero": ref[k]["excludes_zero"],
                      "jackknife_min": jv[jmin], "jackknife_min_window": jmin,
                      "jackknife_max": jv[jmax], "jackknife_max_window": jmax,
                      "seed_min": sv[smin], "seed_min_seed": int(smin),
                      "seed_max": sv[smax], "seed_max_seed": int(smax)}
        if ref[k]["excludes_zero"] and ref[k]["ci_lo"] > 0:
            rule["applies_to"].append(k)
            if jv[jmin] <= 0 or sv[smin] <= 0:
                rule["violations"].append(k)
    rule["holds"] = not rule["violations"]

    res = {"products": products, "negatives": a.negatives, "match_on": a.match_on,
           "compare": a.compare, "rows": int(len(df)), "positives": int(y.sum()),
           "event_windows": len(ev), "fold_seeds": FOLD_SEEDS, "reported_seed": SEED,
           "summary": summary, "rule": rule, "jackknife": jack, "seeds": seeds}
    if a.within_storm:
        res["within_storm"] = {g: within_storm_interval(df, base[ta], base[tb], g)
                               for g in ("win_id", "win_block")}
        # E4-2: each score against 0.5, and each product against terrain alone
        terr = fit_predict(df, TERRAIN_KEYS, "window")
        others = {ta: base[ta], tb: base[tb], "B3_static_only": terr}
        for t in products:
            col = f"{t}_w_ari7_pct"
            if col in df.columns:
                others[f"B1_lhasa_v1_rule_{t}"] = df[col].to_numpy(dtype=float)
        res["within_storm_levels"] = {
            g: {k: level_interval(df, v, g) for k, v in others.items()}
            for g in ("win_id", "win_block")}
        res["within_storm_vs_terrain"] = {
            g: {t: within_storm_interval(df, base[t], terr, g) for t in products}
            for g in ("win_id", "win_block")}
    if a.temporal:
        tsc = {t: fit_predict(df, [f"{t}_{f}" for f in shared] + TERRAIN_KEYS, "temporal")
               for t in products}
        res["temporal"] = temporal_interval(df, tsc[ta], tsc[tb])
    res["_meta"] = provenance(argv, t0)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({"summary": summary, "rule": rule,
                      "within_storm": res.get("within_storm"),
                      "within_storm_levels": res.get("within_storm_levels"),
                      "temporal": {k: v for k, v in (res.get("temporal") or {}).items()
                                   if k != "lowo"}}, indent=1))
    return res


if __name__ == "__main__":
    main()
