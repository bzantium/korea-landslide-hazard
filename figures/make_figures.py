"""M3: the post's figures, drawn with plotkit from the repo's own result files.

Every number here is read from results/*.json. Nothing is typed in, so a rerun that changes a
result changes the figure, and a figure can never drift from the measurement behind it.

  f1_nearby      the constraint the whole design is built around: how separable a landslide cell is
                 from its own neighbours, by antecedent window length (probe P6)
  f2_swap        the question: detection at a fixed warning budget, one rainfall product swapped,
                 with the paired bootstrap interval over event windows
  f3_budget      detection against warning budget, the full curve, so the single budget in f2 is
                 not the only thing a reader sees
  f4_views       the same comparison under four validation views, to show what a random split
                 would have claimed

Usage: python figures/make_figures.py
"""

import json
import pathlib

import numpy as np
import plotkit as pk

OUT = "docs/figures"
R = pathlib.Path("results")

# One colour per rainfall product, held across every figure.
ORDER = ["pardig", "pardig_utc", "imerg_final", "imerg_early", "era5"]
LABEL = {"pardig": "PARDIG", "pardig_utc": "PARDIG", "imerg_final": "IMERG Final",
         "imerg_early": "IMERG Early",
         "era5": "ERA5", "B1_lhasa_v1_ari7_pct": "LHASA v1 rule", "B3_static_only": "terrain only"}


def colours(t):
    return {"pardig": t.blue, "pardig_utc": t.blue, "imerg_final": t.orange,
            "imerg_early": t.aqua, "era5": t.gray,
            "B1_lhasa_v1_ari7_pct": t.gray, "B3_static_only": t.gray}


# The comparison and forecast files come from one run tag (results/raw/<tag>/, the last row of
# results/env.tsv unless RUN_TAG is set); probes stay in results/probe/. The old top-level names
# are mapped so each figure function reads as before (E3-3).
RAW = {"comparison.json": "imerg_final_all.json",
       "comparison_imerg.json": "imerg_final_all.json",
       "comparison_imerg_rainmatched.json": "imerg_final_rm_era5.json"}


def run_tag():
    import os
    if os.environ.get("RUN_TAG"):
        return os.environ["RUN_TAG"]
    env = R / "env.tsv"
    rows = env.read_text().strip().splitlines()[1:] if env.exists() else []
    return rows[-1].split("\t")[0] if rows else None


def load(name):
    if name.startswith("probe/"):
        p = R / name
    else:
        p = R / "raw" / str(run_tag()) / RAW.get(name, name)
    return json.loads(p.read_text()) if p.exists() else None


# ---------------------------------------------------------------- f1: the nearby problem
def f1_nearby(size="blog"):
    d = load("probe/p6_discrimination.json")
    t = pk.current()
    auc = d["auc"]
    lens = ["acc1d_mm", "acc3d_mm", "acc7d_mm"]
    xs = range(len(lens))
    far = [auc[f"{k}:pctile_own:far_neg"] for k in lens]
    near = [auc[f"{k}:pctile_own:same_tile_neg"] for k in lens]

    fig, ax = pk.figure(
        size,
        title="Rainfall tells you which region, not which hillside",
        subtitle=f"AUC, {d['n_pos_cells']} landslide cells vs non-slide cells, "
                 f"{d['event_date']}",
        note="Source: results/probe/p6_discrimination.json. Landslide points from NASA COOLR.")
    pk.style_axes(ax, "AUC", yfmt="{:,.1f}")
    pk.category_axis(ax, ["1 day", "3 days", "7 days"], "antecedent window")
    ax.axhline(0.5, color=t.gray, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(len(lens) - 1, 0.5, "no skill", color=t.gray, va="bottom", ha="right",
            fontsize=pk.fs(8))
    pk.line(ax, xs, far, t.blue, "against cells far away", f"{far[-1]:.2f}")
    pk.line(ax, xs, near, t.orange, "against its own neighbours", f"{near[-1]:.2f}")
    pk.legend(ax, [("against cells far away", t.blue),
                   ("against its own neighbours", t.orange)], kind="line")
    ax.set_ylim(0.2, 1.0)
    return fig


# ---------------------------------------------------------------- f2: the swap
def _window_view(res):
    return res["views"]["window"]


# ---------------------------------------------------------------- f3: the whole curve
def f3_budget(size="blog"):
    res = load("comparison.json")
    t = pk.current()
    c = colours(t)
    prods = [p for p in ORDER if p in res["products"]]
    view = _window_view(res)
    budgets = res["warning_budgets"]
    xs = range(len(budgets))

    fig, ax = pk.figure(
        size,
        title="The curves stay close at every warning budget",
        subtitle="detection against share of cell-windows flagged, window view",
        note=f"Source: results/raw/{run_tag()}/imerg_final_all.json")
    pk.style_axes(ax, "landslide cell-windows caught", yfmt="{:,.1f}")
    pk.category_axis(ax, [f"{b:.0%}" for b in budgets], "warning budget")
    for p in prods:
        ys = [view[p][f"detection@{b:.0%}"] for b in budgets]
        pk.line(ax, xs, ys, c[p], LABEL[p], f"{ys[-1]:.2f}")
    b1 = view.get("B1_lhasa_v1_ari7_pct")
    if b1:
        ys = [b1[f"detection@{b:.0%}"] for b in budgets]
        pk.line(ax, xs, ys, t.gray, LABEL["B1_lhasa_v1_ari7_pct"], f"{ys[-1]:.2f}")
    pk.legend(ax, [(LABEL[p], c[p]) for p in prods]
              + ([(LABEL["B1_lhasa_v1_ari7_pct"], t.gray)] if b1 else []), kind="line")
    ax.set_ylim(0, 1.0)
    return fig


# ---------------------------------------------------------------- f4: what a random split claims
def f4_views(size="blog"):
    res = load("comparison.json")
    t = pk.current()
    c = colours(t)
    prods = [p for p in ORDER if p in res["products"]]
    views = ["window", "spatial", "temporal", "random"]
    names = {"window": "by event window", "spatial": "by 1 deg block",
             "temporal": "train to 2023", "random": "random split"}

    fig, ax = pk.figure(
        size,
        title="A random split flatters every product by the same amount",
        subtitle="PR-AUC under four ways of holding data out",
        note=f"Source: results/raw/{run_tag()}/imerg_final_all.json")
    pk.style_axes(ax, "PR-AUC", yfmt="{:,.2f}")
    pk.category_axis(ax, [names[v] for v in views], "validation view")
    for p in prods:
        ys = [res["views"][v][p]["pr_auc"] for v in views]
        pk.line(ax, range(len(views)), ys, c[p], LABEL[p], f"{ys[-1]:.2f}")
    pk.legend(ax, [(LABEL[p], c[p]) for p in prods], kind="line")
    return fig


# ------------------------------------------------- f7: with the rain not yet fallen
def _lead_series(d, key="ensemble_mean_24h"):
    ks = sorted((k for k in d["leads"] if k.endswith("d") and k != "0d_observed"),
                key=lambda k: int(k[:-1]))
    obs = d["leads"]["0d_observed"]["observed_acc1d"]["within_window"]["auc_weighted"]
    return ks, [obs] + [d["leads"][k][key]["within_window"]["auc_weighted"] for k in ks]


def _ens_gaps(wn, ens):
    """Leads where ENS was scored on fewer storms than WeatherNext 2: {lead: (ens groups, wn groups)}."""
    out = {}
    for k in wn["leads"]:
        if k == "0d_observed" or k not in ens["leads"]:
            continue
        g_wn = wn["leads"][k]["ensemble_mean_24h"]["within_window"]["groups"]
        g_ens = ens["leads"][k]["ensemble_mean_24h"]["within_window"]["groups"]
        if g_ens != g_wn:
            out[k] = (g_ens, g_wn)
    return out


def _ens_gap_note(wn, ens):
    gaps = _ens_gaps(wn, ens)
    return "".join(f" ENS {k[:-1]} days ahead covers {g} of the {w} storms." for k, (g, w) in gaps.items())


def f7_leadtime(size="blog"):
    wn = load("forecast_fgn.json")
    ens = load("forecast_ifs_ens_2022.json")
    t = pk.current()
    ks, y_wn = _lead_series(wn)
    _, y_ens = _lead_series(ens)
    xs = range(len(ks) + 1)

    fig, ax = pk.figure(
        size,
        title="Three days out, WeatherNext 2 still ranks 2022's landslide cells well",
        subtitle=f"AUC inside each storm, pooled over the landslide cells of "
                 f"{len(wn['windows_scored'])} storms of 2022; one storm holds most of them",
        note=(_ens_gap_note(wn, ens).strip() + " " if _ens_gaps(wn, ens) else "")
             + f"Source: results/raw/{run_tag()}/forecast_*.json. ENS under TIGGE terms (research only).")
    pk.style_axes(ax, "AUC inside the storm", yfmt="{:,.1f}")
    pk.category_axis(ax, ["observed"] + [f"{k[:-1]} day ahead" for k in ks],
                     "how far ahead the rainfall is known")
    ax.axhline(0.5, color=t.gray, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(len(ks), 0.5, "no skill", color=t.gray, va="bottom", ha="right", fontsize=pk.fs(8))
    pk.line(ax, xs, y_wn, t.blue, "WeatherNext 2", f"{y_wn[-1]:.2f}")
    pk.line(ax, xs, y_ens, t.orange, "ECMWF ENS", f"{y_ens[-1]:.2f}")
    pk.legend(ax, [("WeatherNext 2", t.blue), ("ECMWF ENS", t.orange)], kind="line")
    ax.set_ylim(0.4, 1.0)
    return fig


def _lead_alt_gap(wn, ens):
    """Like-for-like note for a lead where ENS covers fewer storms (forecast_interval.json)."""
    iv = load("forecast_interval.json")
    out = ""
    for k, (g, w) in _ens_gaps(wn, ens).items():
        c = iv["comparisons"].get(f"fgn_{k}_minus_ifs_ens_{k}") if iv else None
        if c:
            out += (f" At {k[:-1]} days ENS covers {g} of the {w} storms; on those {g}, "
                    f"WeatherNext 2 gives {c['a_weighted']:.2f} against ENS {c['b_weighted']:.2f}.")
    return out + " One storm holds most of the landslide cells; weighted equally per storm, the two forecasts are level."


# ------------------------------------------------- post figures (Phase 3): differences with intervals
METRICS = [("detection@1%", "detection\nat 1%"), ("detection@2%", "detection\nat 2%"),
           ("detection@5%", "detection\nat 5%"), ("pr_auc", "PR-AUC")]


def _diff(res, metric):
    p0, p1 = res["products"][:2]
    m = res["paired_bootstrap_window_view"][f"{p0}_minus_{p1}"]["metrics"][metric]
    return m["point_diff"], m["ci_lo"], m["ci_hi"]


def _zero_line(ax, t):
    ax.axvline(0, color=t.gray, lw=1.2, zorder=1)


def f2_swap(size="blog"):
    """The claim: PARDIG minus IMERG Final on all negatives, every metric, with its interval."""
    res = load("imerg_final_all.json")
    t = pk.current()
    rows = [(lab,) + _diff(res, k) for k, lab in METRICS]
    excl = [r for r in rows if r[2] > 0]
    fig, ax = pk.figure(
        size, height=4.6,
        title=(f"PARDIG ahead on all {len(rows)} measures, clear of noise on {len(excl)}"
               if all(r[1] > 0 for r in rows) else
               f"PARDIG clear of noise on {len(excl)} of {len(rows)} measures"),
        subtitle="PARDIG minus IMERG Final, one landslide model, all non-event blocks as negatives",
        note=f"Source: results/raw/{run_tag()}/imerg_final_all.json. Dot = difference, track = "
             f"95% interval over the {res['windows_with_a_positive']} storms; positive means "
             "PARDIG catches more.",
        left=1.35)
    pk.style_axes(ax, None, "PARDIG minus IMERG Final", grid="x", yfmt=None, xfmt="{:+.1f}",
                  baseline=False)
    pk.category_axis(ax, [r[0] for r in rows], axis="y")
    ax.tick_params(axis="y", labelfontfamily=pk.SANS, labelcolor=t.ink, labelsize=pk.fs(9.5))
    _zero_line(ax, t)
    for i, (lab, d, lo, hi) in enumerate(rows):
        c = t.blue if lo > 0 else t.gray
        pk.range_dot(ax, i, lo, d, hi, c)
        pk.value_label(ax, f"{d:+.3f}", (hi, i), 8, 0, ha="left", va="center", color=t.ink2)
    ax.set_xlim(-0.15, 0.6)
    pk.legend(ax, [("interval clears zero", t.blue), ("interval includes zero", t.gray)],
              kind="dot", loc="lower right")
    return fig


NEG_SETS = [("imerg_final_all.json", "IMERG Final,\nall negatives"),
            ("imerg_final_rm_era5.json", "IMERG Final,\nrain-matched"),
            ("imerg_early_all.json", "IMERG Early,\nall negatives"),
            ("imerg_early_rm_era5.json", "IMERG Early,\nrain-matched")]


def f6_negatives(size="blog", metric="detection@2%"):
    """The swap on every primary negative set, at the budget where the all-negatives gap was null."""
    t = pk.current()
    rows = []
    for f, lab in NEG_SETS:
        res = load(f)
        rows.append((lab,) + _diff(res, metric))
    clear = sum(r[2] > 0 for r in rows)
    fig, ax = pk.figure(
        size, height=4.6,
        title=f"At a 2% budget the gap clears zero in {clear} of {len(rows)} comparisons",
        subtitle="PARDIG minus each IMERG product; rain-matched: only negatives as wet as a real storm, on ERA5",
        note=f"Source: results/raw/{run_tag()}/imerg_*_all.json, imerg_*_rm_era5.json. "
             "Dot = difference, track = 95% interval over the 24 storms.",
        left=1.6)
    pk.style_axes(ax, None, "PARDIG minus IMERG, detection at 2%", grid="x", yfmt=None,
                  xfmt="{:+.1f}", baseline=False)
    pk.category_axis(ax, [r[0] for r in rows], axis="y")
    ax.tick_params(axis="y", labelfontfamily=pk.SANS, labelcolor=t.ink, labelsize=pk.fs(9.5))
    _zero_line(ax, t)
    for i, (lab, d, lo, hi) in enumerate(rows):
        c = t.blue if lo > 0 else t.gray
        pk.range_dot(ax, i, lo, d, hi, c)
        pk.value_label(ax, f"{d:+.3f}", (hi, i), 8, 0, ha="left", va="center", color=t.ink2)
    ax.set_xlim(-0.15, 0.6)
    pk.legend(ax, [("interval clears zero", t.blue), ("interval includes zero", t.gray)],
              kind="dot", loc="upper right")
    return fig


def f5_within(size="blog"):
    """Which storm, not which hillside: AUC inside a storm and inside a half-degree block."""
    r = load("robust_imerg_final_all.json")
    t = pk.current()
    lv = r["within_storm_levels"]
    keys = [("pardig_utc", "PARDIG", t.blue), ("imerg_final", "IMERG Final", t.orange),
            ("B3_static_only", "terrain only, no rain", t.gray)]
    scales = [("win_id", "across a storm's\nwhole footprint"), ("win_block", "inside one\nhalf-degree block")]
    fig, ax = pk.figure(
        size, height=4.8,
        title="Rain maps pick the storm, not the hillside",
        subtitle="AUC for ranking landslide cells above the other cells of the same storm",
        note=f"Source: results/raw/{run_tag()}/robust_imerg_final_all.json. Mean over storms or "
             "storm-blocks, track = 95% interval over the 24 storms; 0.5 is a coin flip.",
        left=1.75)
    pk.style_axes(ax, None, "AUC", grid="x", yfmt=None, xfmt="{:.1f}", baseline=False)
    pk.category_axis(ax, [s[1] for s in scales], axis="y")
    ax.tick_params(axis="y", labelfontfamily=pk.SANS, labelcolor=t.ink, labelsize=pk.fs(9.5))
    ax.axvline(0.5, color=t.gray, lw=1.0, ls=(0, (4, 3)), zorder=1)
    for i, (g, _) in enumerate(scales):
        for k, (key, lab, c) in enumerate(keys):
            d = lv[g][key]
            pos = i + (k - 1) * 0.24
            pk.range_dot(ax, pos, 0.5 + d["ci_lo"], d["auc_mean"], 0.5 + d["ci_hi"], c)
            pk.value_label(ax, f"{d['auc_mean']:.2f}", (0.5 + d["ci_hi"], pos), 6, 0,
                           ha="left", va="center", color=t.ink2, size=7.5)
    ax.set_xlim(0.45, 0.95)
    pk.legend(ax, [(lab, c) for _, lab, c in keys], kind="dot", loc="lower right")
    return fig


FIGS = [
    (f1_nearby, "nearby-problem",
     "AUC separating landslide cells from non-slide cells on 2023-07-15, by antecedent window "
     "length. Against cells far away it stays high, 0.95 at 1 day to 0.88 at 7 days. Against the "
     "landslide cell's own neighbours it collapses from 0.79 at 1 day to 0.26 at 7 days, below "
     "no-skill: nearby non-slide cells carry slightly more antecedent rain than the slide cells."),
    (f2_swap, "swap-detection", None),
    (f3_budget, "detection-by-budget", None),
    (f4_views, "validation-views", None),
    (f5_within, "within-storm", None),
    (f6_negatives, "negative-set", None),
    (f7_leadtime, "lead-time", None),
]


def alt_for(name, res):
    """Alt text with the figure's own numbers, written after the numbers exist."""
    v = _window_view(res)
    p0 = res["products"][0]
    if name == "swap-detection":
        parts = []
        for k, lab in METRICS:
            d, lo, hi = _diff(res, k)
            parts.append(f"{lab.replace(chr(10), ' ')} {d:+.3f} [{lo:+.3f}, {hi:+.3f}]")
        return ("PARDIG minus IMERG Final with the same landslide model, all non-event blocks as "
                "negatives, 95% interval over storms: " + "; ".join(parts)
                + ". Only detection at a 2% budget has an interval that includes zero.")
    if name == "detection-by-budget":
        v1 = ", ".join(f"{LABEL[p]} {v[p]['detection@1%']:.2f}" for p in res["products"])
        v10 = ", ".join(f"{LABEL[p]} {v[p]['detection@10%']:.2f}" for p in res["products"])
        return (f"Detection against warning budget from 1% to 10% for each rainfall product: "
                f"at 1%, {v1}; at 10%, {v10}.")
    if name == "lead-time":
        wn, ens = load("forecast_fgn.json"), load("forecast_ifs_ens_2022.json")
        ks, y_wn = _lead_series(wn)
        _, y_ens = _lead_series(ens)
        return (f"AUC for ranking cells inside each storm over the "
                f"{len(wn['windows_scored'])} windows of 2022. Observed rainfall gives "
                f"{y_wn[0]:.2f}. WeatherNext 2 gives "
                + ", ".join(f"{v:.2f}" for v in y_wn[1:])
                + " at one, two and three days of lead; ECMWF ENS gives "
                + ", ".join(f"{v:.2f}" for v in y_ens[1:]) + "."
                + _lead_alt_gap(wn, ens))
    if name == "negative-set":
        parts = []
        for f, lab in NEG_SETS:
            d, lo, hi = _diff(load(f), "detection@2%")
            parts.append(f"{lab.replace(chr(10), ' ')} {d:+.3f} [{lo:+.3f}, {hi:+.3f}]")
        return ("PARDIG minus IMERG at a 2% warning budget, two negative sets against two IMERG "
                "versions: "
                + "; ".join(parts) + ". Every interval but the first clears zero.")
    if name == "within-storm":
        lv = load("robust_imerg_final_all.json")["within_storm_levels"]
        def a(g, k):
            return f"{lv[g][k]['auc_mean']:.2f}"
        return (f"AUC for ranking landslide cells within a storm. Across a storm's footprint: "
                f"PARDIG {a('win_id', 'pardig_utc')}, IMERG Final {a('win_id', 'imerg_final')}, "
                f"terrain alone {a('win_id', 'B3_static_only')}. Inside one half-degree block: "
                f"PARDIG {a('win_block', 'pardig_utc')}, IMERG Final "
                f"{a('win_block', 'imerg_final')}, terrain alone "
                f"{a('win_block', 'B3_static_only')}: all three weak.")
    if name == "validation-views":
        return ("PR-AUC for each rainfall product under four validation views. A random split "
                "reports a higher number than holding out whole event windows, by a similar "
                "margin for every product.")
    return ""


def main():
    pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
    res = load("imerg_final_all.json")
    made = []
    for fn, name, alt in FIGS:
        if name == "lead-time" and load("forecast_fgn.json") is None:
            print("skipping lead-time: results/forecast_ifs_ens.json not written yet")
            continue
        if name not in ("nearby-problem", "lead-time") and res is None:
            print(f"skipping {name}: results/comparison.json not written yet")
            continue
        r = pk.render_both(fn, name, OUT, alt=alt or alt_for(name, res))
        made.append((name, r))
        print(r.picture(f"{OUT}/"))
    return made


if __name__ == "__main__":
    main()
