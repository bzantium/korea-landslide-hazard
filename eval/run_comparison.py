"""M2: the question. Same model, same folds, same days, one rainfall product swapped.

For each rainfall product it fits one gradient-boosted tree model on (rainfall window features +
static terrain) and scores it out-of-fold, then compares products on the same folds with a paired
bootstrap over windows. Nothing here is tuned per product: identical hyperparameters, identical
features by name, identical folds. That is the whole point, and it is the only way the swap is
interpretable.

Validation views, all reported:
  window      grouped 8-fold over event windows, whole windows held out together. The primary
              view: a landslide window is one correlated event, so this is the only split where a
              fold is independent of the rows it is scoring.
  spatial     grouped 6-fold over 1 degree blocks. Called spatial-block CV, not
              leave-region-out by 시도, because we have no 시도 polygon for every cell: a cell's
              region is known only where a label put it there.
  temporal    train on windows ending 2023 or earlier, test on 2024-2025.
  random      a plain random split, shown only to quantify how optimistic it is.

Headline metrics: detection rate at a fixed warning budget (what fraction of landslide cell-windows
we catch if we are willing to flag the top X% of all cell-windows) and PR-AUC, with log loss as the
proper score. ROC-AUC appears in the output but is never the headline: at this base rate it barely
moves.

Baselines, fit and scored on the same folds:
  B1   LHASA v1's rule as a score: the ari7 percentile (the published rule thresholds it at p95 and
       ANDs a susceptibility class; as a ranking score the percentile itself is the fair form)
  B3   static terrain only, no rainfall at all: separates "where" from "when"

Usage: python eval/run_comparison.py --products pardig,imerg_final,era5 --labels <positives.parquet>
"""

import argparse
import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, log_loss, roc_auc_score

WARNING_BUDGETS = (0.01, 0.02, 0.05, 0.10)
SEED = 20261217
TERRAIN_KEYS = ["slope_mean", "slope_max", "relief", "f10", "f15", "f25",
                "curv_mean", "concave_frac", "elev_mean"]


def detection_at_budget(y, s, budget):
    """Fraction of positives caught when the top `budget` share of all rows is flagged."""
    n_flag = max(1, int(round(budget * len(s))))
    idx = np.argsort(-s, kind="stable")[:n_flag]
    return float(y[idx].sum() / max(1, y.sum()))


def within_window(df, s, mask, budget=0.02, group="win_id"):
    """Rank cells INSIDE each labelled window, so the between-window signal cannot help.

    The pooled metrics flatter a rainfall product for a reason that has nothing to do with picking
    hillsides: most of the separation is between a storm window and an ordinary one, which any
    rain gauge gets right. A score that knew only "this window was wet" and nothing about location
    already reaches most of the pooled detection. This asks the harder question instead: given that
    a damaging storm is happening, does the product put the landslide cells at the top of that
    storm's own cells? Detection is the share of positives caught when the top `budget` of each
    window's cells is flagged, and the AUC is pooled over windows.
    """
    y = df["y"].to_numpy(dtype=int)
    g = df[group].to_numpy()
    caught = tot = catchable = 0
    aucs, ws = [], []
    for w in np.unique(g[mask]):
        m = mask & (g == w)
        yy, ss = y[m], s[m]
        if yy.sum() == 0 or yy.sum() == len(yy):
            continue
        n_flag = max(1, int(round(budget * len(ss))))
        idx = np.argsort(-ss, kind="stable")[:n_flag]
        caught += int(yy[idx].sum())
        tot += int(yy.sum())
        # What a perfect ranking could catch with the same per-group budget (E5b): a window with
        # 80 positives and 2,000 cells can flag only 40, so raw detection has a ceiling below 1.
        catchable += min(int(yy.sum()), n_flag)
        aucs.append(roc_auc_score(yy, ss))
        ws.append(int(yy.sum()))
    if not tot:
        return None
    return {"detection": caught / tot, "positives": tot, "groups": len(aucs),
            "ceiling": catchable / tot, "detection_of_ceiling": caught / max(1, catchable),
            "auc_per_group": [float(x) for x in aucs],
            "auc_mean": float(np.mean(aucs)),
            "auc_weighted": float(np.average(aucs, weights=ws)),
            "budget": budget, "grouped_by": group}


def metrics(y, s):
    out = {
        "n": int(len(y)), "positives": int(y.sum()),
        "base_rate": float(y.mean()),
        "pr_auc": float(average_precision_score(y, s)) if y.sum() else None,
        "roc_auc": float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else None,
    }
    for b in WARNING_BUDGETS:
        out[f"detection@{b:.0%}"] = detection_at_budget(y, s, b)
    return out


def grouped_folds(i, groups, keys, k, seed=SEED):
    """k folds over whole groups, dealt so every row is scored out of fold exactly once.

    Groups are dealt round robin after shuffling, which keeps fold sizes close and, because the
    positive windows are dealt first by the caller, spreads them evenly instead of landing three in
    one fold and none in another.
    """
    rng = np.random.default_rng(seed)
    order = list(keys)
    rng.shuffle(order)
    assign = {g: n % k for n, g in enumerate(order)}
    fold_of = np.array([assign[g] for g in groups])
    for f in range(k):
        m = fold_of == f
        if not m.any():
            continue
        yield i[~m], i[m]


def folds(df, kind, seed=SEED):
    """Yield (train_idx, test_idx) for a named validation view. `seed` deals the grouped folds
    (E1c refits with other seeds; every reported number uses SEED)."""
    i = np.arange(len(df))
    if kind == "window":
        # Grouped k-fold over event windows, not strict leave-one-window-out. Leaving out one
        # window at a time looks purer but was wrong here: only 24 of the 188 windows contain a
        # landslide, so scoring only those folds threw away every negative window and reported a
        # base rate of 2.6% against the real 0.33%, which also made the fitted models and the
        # unfitted LHASA baseline incomparable because they were scored on different rows. Dealing
        # whole windows into 8 folds keeps a window's correlated rows together, which is the point,
        # and still scores all 226,728 rows out of fold.
        wins = df["win_id"].values
        has_pos = df.groupby("win_id")["y"].max()
        keys = list(has_pos[has_pos > 0].index) + list(has_pos[has_pos == 0].index)
        yield from grouped_folds(i, wins, keys, k=8, seed=seed)
    elif kind == "spatial":
        blk = df["block"].values
        has_pos = df.groupby("block")["y"].max()
        keys = list(has_pos[has_pos > 0].index) + list(has_pos[has_pos == 0].index)
        yield from grouped_folds(i, blk, keys, k=6, seed=seed)
    elif kind == "temporal":
        te = df["win_start"].values >= np.datetime64("2024-01-01")
        yield i[~te], i[te]
    elif kind == "random":
        rng = np.random.default_rng(SEED)
        p = rng.permutation(len(df))
        cut = int(0.75 * len(df))
        yield p[:cut], p[cut:]
    else:
        raise ValueError(kind)


def fit_predict(df, feats, view, seed=SEED):
    """Out-of-fold scores for one feature set and one validation view."""
    s = np.full(len(df), np.nan)
    X = df[feats].to_numpy(dtype=np.float64)
    y = df["y"].to_numpy(dtype=int)
    # Rainfall features are monotone-increasing in risk; terrain is left unconstrained because
    # curvature and elevation are not monotone in any direction we can defend.
    mono = [1 if ("w_" in f) else 0 for f in feats]
    for tr, te in folds(df, view, seed=seed):
        if y[tr].sum() == 0:
            continue
        # No class weighting. Balancing the classes would make every predicted probability about
        # 500 times too large at this base rate, which leaves log loss and the reliability diagram
        # meaningless, and the headline metrics (detection at a budget, PR-AUC) are rank-based and
        # barely move. A calibrated probability is worth more here than a balanced one.
        m = HistGradientBoostingClassifier(
            max_depth=3, max_iter=300, learning_rate=0.05, l2_regularization=1.0,
            min_samples_leaf=50, monotonic_cst=mono, random_state=SEED,
        )
        m.fit(X[tr], y[tr])
        s[te] = m.predict_proba(X[te])[:, 1]
    return s


BOOT_BUDGETS = (0.01, 0.02, 0.05)


class _Ranked:
    """One score vector, sorted once, so a bootstrap resample costs O(rows) and no sort.

    A resample over windows is represented by a weight per row (how many times its window was
    drawn). Walking the fixed descending order with those weights gives exactly what sorting the
    concatenated resample would give, ties included: tied rows are grouped for PR-AUC as sklearn
    does, and detection breaks ties in the stable row order as `detection_at_budget` does.
    """

    def __init__(self, s, y):
        self.order = np.argsort(-s, kind="stable")
        ss = s[self.order]
        self.ys = y[self.order].astype(np.float64)
        self.tie_end = np.r_[ss[1:] != ss[:-1], True]

    def metrics(self, w):
        ws = w[self.order]
        tp = np.cumsum(self.ys * ws)
        cw = np.cumsum(ws)
        P, W = tp[-1], cw[-1]
        out = {}
        for b in BOOT_BUDGETS:
            n_flag = max(1, int(round(b * W)))
            k = int(np.searchsorted(cw, n_flag))
            before = tp[k - 1] if k else 0.0
            done = cw[k - 1] if k else 0.0
            out[f"detection@{b:.0%}"] = float((before + self.ys[k] * (n_flag - done)) / P)
        e = self.tie_end
        tpe, ne = tp[e], cw[e]
        prec = np.divide(tpe, ne, out=np.zeros_like(tpe), where=ne > 0)
        rec = tpe / P
        out["pr_auc"] = float(np.sum(np.diff(np.r_[0.0, rec]) * prec))
        return out


def paired_bootstrap(df, sa, sb, budget=0.02, n=2000):
    """Paired bootstrap over windows of metric(a) - metric(b), for det@1/2/5% and PR-AUC.

    The top-level keys keep the det@2% reading the results page has always used; `metrics` holds
    every metric, each with its full-sample difference, interval and P(b better).
    """
    rng = np.random.default_rng(SEED)
    wins = df["win_id"].unique()
    code = pd.Index(wins).get_indexer(df["win_id"].values)
    y = df["y"].to_numpy(dtype=int)
    ra, rb = _Ranked(sa, y), _Ranked(sb, y)
    pos_per_win = np.bincount(code, weights=y, minlength=len(wins))
    ones = np.ones(len(y))
    point_a, point_b = ra.metrics(ones), rb.metrics(ones)
    diffs = {k: [] for k in point_a}
    for _ in range(n):
        pick = rng.choice(len(wins), size=len(wins), replace=True)
        cnt = np.bincount(pick, minlength=len(wins)).astype(np.float64)
        if (cnt * pos_per_win).sum() == 0:
            continue
        w = cnt[code]
        ma, mb = ra.metrics(w), rb.metrics(w)
        for k in diffs:
            diffs[k].append(ma[k] - mb[k])
    mets = {}
    for k, v in diffs.items():
        d = np.array(v)
        mets[k] = {"point_diff": point_a[k] - point_b[k], "a": point_a[k], "b": point_b[k],
                   "mean_diff": float(d.mean()), "ci_lo": float(np.percentile(d, 2.5)),
                   "ci_hi": float(np.percentile(d, 97.5)), "p_b_better": float((d < 0).mean()),
                   "excludes_zero": bool(np.percentile(d, 2.5) > 0 or np.percentile(d, 97.5) < 0)}
    key = f"detection@{budget:.0%}"
    m2 = mets[key]
    # point_diff (full sample) is the number to quote; mean_diff (bootstrap mean) is kept only so
    # older readers of this file do not break (E3-2)
    return {"point_diff": m2["point_diff"], "mean_diff": m2["mean_diff"],
            "ci_lo": m2["ci_lo"], "ci_hi": m2["ci_hi"],
            "n_boot": len(diffs[key]), "budget": budget, "p_b_better": m2["p_b_better"],
            "metrics": mets}


def build_table(products, feature_dir, labels, terrain, negatives="all", match_on_arg="ref",
                drop_features=""):
    """The scored table: one row per land cell-window, features of every product, terrain, labels.

    Returns (df, shared feature names, matching record or None). Shared by run_comparison.py and
    robustness.py so both score exactly the same rows.
    """
    a = argparse.Namespace(feature_dir=feature_dir, labels=labels, terrain=terrain,
                           negatives=negatives, match_on=match_on_arg,
                           drop_features=drop_features)
    fdir = pathlib.Path(a.feature_dir)

    # ---- assemble the table ------------------------------------------------------
    base = None
    shared_feats = None
    for tag in products:
        w = pd.read_parquet(track(fdir / f"windows_{tag}.parquet"))
        key = ["win_start", "win_end", "win_kind", "win_landslides", "win_days", "cell",
               "lat", "lon"]
        cols = key + [c for c in w.columns if c.startswith(f"{tag}_")]
        w = w[cols]
        base = w if base is None else base.merge(w, on=key, how="inner")
        names = {c[len(tag) + 1:] for c in w.columns if c.startswith(f"{tag}_")}
        shared_feats = names if shared_feats is None else (shared_feats & names)
    shared_feats = sorted(shared_feats - {f for f in a.drop_features.split(",") if f})
    match_on = products[:1] if a.match_on == "ref" else [m for m in a.match_on.split(",") if m]
    key = ["win_start", "win_end", "cell"]
    for m in match_on:
        if m in products:
            continue
        # A product that only chooses the negatives: its rain decides which blocks count as wet,
        # and it never enters a model.
        w = pd.read_parquet(track(fdir / f"windows_{m}.parquet"), columns=key + [f"{m}_w_acc1d"])
        n0 = len(base)
        base = base.merge(w, on=key, how="left")
        assert len(base) == n0 and base[f"{m}_w_acc1d"].notna().any(), m
    df = base

    # Terrain is joined by nearest grid index, not by a rounded coordinate key. The two grids do
    # agree to 1e-14 here, but a rounded key is exactly the kind of join that silently dropped a
    # column of PARDIG cells earlier in this build, and nearest-index costs nothing.
    ter = np.load(track(a.terrain))
    tlat, tlon = ter["lat"], ter["lon"]
    ii = np.abs(df["lat"].to_numpy(dtype=float)[:, None] - tlat[None, :]).argmin(axis=1)
    jj = np.abs(df["lon"].to_numpy(dtype=float)[:, None] - tlon[None, :]).argmin(axis=1)
    assert np.abs(tlat[ii] - df["lat"].to_numpy(dtype=float)).max() < 0.051
    assert np.abs(tlon[jj] - df["lon"].to_numpy(dtype=float)).max() < 0.051
    for k in TERRAIN_KEYS:
        df[k] = ter[k][ii, jj]
    # Land is land_frac > 0.5, the same test build_terrain.py and probe P3 used. Testing only for a
    # finite slope would keep cells that are one percent island and 99 percent sea.
    land = np.isfinite(df["slope_mean"].to_numpy(dtype=float)) & (ter["land_frac"][ii, jj] > 0.5)
    df = df[land].reset_index(drop=True)

    pos = pd.read_parquet(track(a.labels))  # win_start, win_end, lat, lon, n
    pos["key"] = (pos["win_start"].astype(str) + "|"
                  + pos["lat"].round(1).astype(str) + "|" + pos["lon"].round(1).astype(str))
    df["key"] = (df["win_start"].astype(str) + "|"
                 + df["lat"].round(1).astype(str) + "|" + df["lon"].round(1).astype(str))
    df["y"] = df["key"].isin(set(pos["key"])).astype(int)

    df["win_start"] = pd.to_datetime(df["win_start"]).values.astype("datetime64[D]")
    df["win_id"] = df["win_start"].astype(str) + "_" + df["win_end"].astype(str)
    df["block"] = (np.floor(df["lat"]).astype(int).astype(str) + "_"
                   + np.floor(df["lon"]).astype(int).astype(str))
    # window crossed with a half-degree block: the hardest honest comparison, "same storm, same
    # neighbourhood, which cell". P6 measured this on one event and it is where rainfall stops
    # helping; this computes it over all 24 windows.
    df["win_block"] = (df["win_id"] + "|" + (df["lat"] * 2).round().astype(int).astype(str)
                       + "_" + (df["lon"] * 2).round().astype(int).astype(str))

    matching = None
    if a.negatives == "rain_matched":
        # A negative block is kept if its wettest cell-day reaches the 10th percentile of the
        # labelled windows' wettest cell-days, judged on each product in `match_on` with that
        # product's own threshold. Judging on one of the compared products (the original E2 rule,
        # match_on = ref) hands that product negatives it already calls wet; ERA5, which is in no
        # comparison of the IMERG arms, is the neutral judge (P2-1).
        neg = df["win_kind"] == "negative"
        keep_neg = None
        matching = {"match_on": match_on, "thresholds_mm": {}}
        for m in match_on:
            col = f"{m}_w_acc1d"
            pos_max = df.loc[~neg].groupby("win_id")[col].max()
            thr = float(np.percentile(pos_max, 10))
            neg_max = df.loc[neg].groupby("win_id")[col].max()
            ok = set(neg_max[neg_max >= thr].index)
            keep_neg = ok if keep_neg is None else keep_neg & ok
            matching["thresholds_mm"][m] = thr
            matching[f"negatives_passing_{m}"] = len(ok)
        matching["negatives_kept"] = len(keep_neg)
        keep = keep_neg | set(df.loc[~neg, "win_id"])
        df = df[df["win_id"].isin(keep)].reset_index(drop=True)

    return df, shared_feats, matching


_INPUTS = set()


def track(path):
    """Note an input file so provenance() can hash it. Returns the path unchanged."""
    _INPUTS.add(str(path))
    return path


def input_hashes():
    """sha256 of every input file read through track(): the label set and feature files are
    gitignored or rebuilt, so git_sha alone does not pin them (R8-3)."""
    import hashlib
    out = {}
    for p in sorted(_INPUTS):
        try:
            out[p] = hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
        except OSError:
            out[p] = None
    return out


def provenance(argv, t0):
    """What made this file: code version, settings, input hashes, library versions, wall time."""
    import platform
    import subprocess
    import sys
    import time

    import sklearn

    def git(*args):
        try:
            return subprocess.run(["git", *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        except Exception:  # noqa: BLE001
            return None

    return {"git_sha": git("rev-parse", "HEAD"),
            "git_dirty": bool(git("status", "--porcelain", "--", "eval", "rain", "scripts",
                                     "labels", "static")),
            "argv": list(argv if argv is not None else sys.argv[1:]),
            "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "wall_s": round(time.time() - t0, 1),
            "python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "sklearn": sklearn.__version__,
            "machine": platform.machine(), "cpus": __import__("os").cpu_count(),
            "inputs_sha256": input_hashes()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--products", default="pardig")
    ap.add_argument("--labels", default="labels/raw/positives.parquet")
    ap.add_argument("--terrain", default="results/features/terrain_0p1.npz")
    ap.add_argument("--feature-dir", default="results/features")
    ap.add_argument("--out", default="results/comparison.json")
    ap.add_argument("--negatives", default="all", choices=["all", "rain_matched"])
    ap.add_argument("--match-on", default="ref",
                    help="which rainfall decides that a negative block is as wet as an event: "
                         "'ref' (the first product, the original E2 rule), a product tag such as "
                         "era5, or several tags joined by commas, each of which must agree")
    ap.add_argument("--drop-features", default="",
                    help="shared feature names to leave out, e.g. w_total,w_total_pct (E13b)")
    ap.add_argument("--views", default="window,spatial,temporal,random")
    a = ap.parse_args(argv)
    import time
    t0 = time.time()

    products = [p for p in a.products.split(",") if p]
    df, shared_feats, matching = build_table(products, a.feature_dir, a.labels, a.terrain,
                                             a.negatives, a.match_on, a.drop_features)

    # ---- run ---------------------------------------------------------------------
    res = {
        "products": products, "shared_features": shared_feats,
        "negatives": a.negatives, "matching": matching,
        "dropped_features": [f for f in a.drop_features.split(",") if f],
        "rows": int(len(df)), "positives": int(df["y"].sum()),
        "base_rate": float(df["y"].mean()),
        "windows_total": int(df["win_id"].nunique()),
        "windows_with_a_positive": int(df.loc[df["y"] == 1, "win_id"].nunique()),
        "cells": int(df["cell"].nunique()),
        "warning_budgets": list(WARNING_BUDGETS),
        "model": "HistGradientBoostingClassifier(max_depth=3, 300 iters, lr 0.05, monotone on rain, no class weighting so probabilities stay calibrated)",
        "views": {},
    }

    scores = {}
    for view in [v for v in a.views.split(",") if v]:
        res["views"][view] = {}
        for tag in products:
            feats = [f"{tag}_{f}" for f in shared_feats] + TERRAIN_KEYS
            s = fit_predict(df, feats, view)
            ok = np.isfinite(s)
            res["views"][view][tag] = metrics(df["y"].to_numpy(dtype=int)[ok], s[ok])
            res["views"][view][tag]["log_loss"] = float(
                log_loss(df["y"].to_numpy(dtype=int)[ok], np.clip(s[ok], 1e-9, 1 - 1e-9),
                         labels=[0, 1]))
            if view == "window":
                scores[tag] = s
                in_labelled = np.isfinite(s) & (df["win_kind"].to_numpy() != "negative")
                res["views"][view][tag]["within_window"] = within_window(df, s, in_labelled)
                res["views"][view][tag]["within_block"] = within_window(
                    df, s, in_labelled, group="win_block")
        # baselines on the same folds
        ref = products[0]
        b3 = fit_predict(df, TERRAIN_KEYS, view)
        ok = np.isfinite(b3)
        res["views"][view]["B3_static_only"] = metrics(df["y"].to_numpy(dtype=int)[ok], b3[ok])
        # B2: a score that knows only how wet the WINDOW was, Korea-wide, and nothing at all about
        # where. It is not a model anyone would deploy; it is here to show how much of the pooled
        # detection is available without locating anything, so the rest of the table can be read
        # honestly. Scored on the same rows as the fitted models.
        wmax = df.groupby("win_id")[f"{ref}_w_acc1d"].transform("max").to_numpy(dtype=float)
        b2 = np.where(np.isfinite(b3), wmax, np.nan)
        okb2 = np.isfinite(b2)
        res["views"][view]["B2_window_wetness_only"] = metrics(
            df["y"].to_numpy(dtype=int)[okb2], b2[okb2])

        b1col = f"{ref}_w_ari7_pct"
        if b1col in df.columns:
            # B1 is not fitted, so it has a score for every row. It is still restricted to the rows
            # this view actually tested, or the temporal and random views would compare a baseline
            # scored on 226,728 rows against models scored on a quarter of them.
            b1 = np.where(np.isfinite(b3), df[b1col].to_numpy(dtype=float), np.nan)
            ok = np.isfinite(b1)
            res["views"][view]["B1_lhasa_v1_ari7_pct"] = metrics(
                df["y"].to_numpy(dtype=int)[ok], b1[ok])
        if view == "window":
            scores["B3_static_only"] = b3
            in_labelled = np.isfinite(b3) & (df["win_kind"].to_numpy() != "negative")
            res["views"][view]["B3_static_only"]["within_window"] = within_window(
                df, b3, in_labelled)
            # E4-2: the same in-block ranking for the rain-free and unfitted scores, so the
            # products' in-block AUCs have a reference point besides 0.5
            res["views"][view]["B3_static_only"]["within_block"] = within_window(
                df, b3, in_labelled, group="win_block")
            if b1col in df.columns:
                okb1 = np.isfinite(df[b1col].to_numpy(dtype=float))
                b1all = df[b1col].to_numpy(dtype=float)
                inl1 = okb1 & (df["win_kind"].to_numpy() != "negative")
                res["views"][view]["B1_lhasa_v1_ari7_pct"]["within_window"] = within_window(
                    df, b1all, inl1)
                res["views"][view]["B1_lhasa_v1_ari7_pct"]["within_block"] = within_window(
                    df, b1all, inl1, group="win_block")

    # ---- the unfitted rule on every product (E6c): the swap with nothing refit ------
    y_all = df["y"].to_numpy(dtype=int)
    for tag in products:
        col = f"{tag}_w_ari7_pct"
        if col not in df.columns or "window" not in res["views"]:
            continue
        r = df[col].to_numpy(dtype=float)
        ok = np.isfinite(r)
        scores[f"B1_rule_{tag}"] = r
        res["views"]["window"][f"B1_rule_{tag}"] = metrics(y_all[ok], r[ok])

    # ---- the comparison ----------------------------------------------------------
    res["paired_bootstrap_window_view"] = {}
    ref = products[0]
    pairs = [(ref, t) for t in products[1:] + ["B3_static_only"]]
    pairs += [(t, f"B1_rule_{t}") for t in products]                 # model minus rule (E6b)
    pairs += [(f"B1_rule_{ref}", f"B1_rule_{t}") for t in products[1:]]  # rule swap (E6c)
    for ta, tb in pairs:
        if ta not in scores or tb not in scores:
            continue
        ok = np.isfinite(scores[ta]) & np.isfinite(scores[tb])
        sub = df[ok].reset_index(drop=True)
        res["paired_bootstrap_window_view"][f"{ta}_minus_{tb}"] = paired_bootstrap(
            sub, scores[ta][ok], scores[tb][ok])
    res["_meta"] = provenance(argv, t0)

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1)[:4000])
    return res


if __name__ == "__main__":
    main()
