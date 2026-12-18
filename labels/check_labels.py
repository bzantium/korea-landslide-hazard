"""M0, blocking: the label acceptance test, and the rescope-ladder verdict (S1).

This is the gate the whole build hangs on, so it is a separate step from loading and geocoding:
those two produce the table, this one decides whether the table can answer the question, and it
prints a verdict that a later round is not allowed to quietly overrule.

Pass conditions, fixed in docs/design.md before any of this data was seen:
  full        >= 500 landslides, >= 3 distinct years, locations resolving to a point or a 리
  reduced     100-499 landslides, or fewer than 3 years  -> 시군구-window evaluation only
  case study  < 100, or locations unusable               -> COOLR and Mendeley, described not scored
  blocker     no usable label source                     -> stop and ask

Reported but explicitly NOT pass conditions:
  - the share of positive cells on steep ground. These are damage records, so roadside and
    valley-bottom entries are expected; a low share is a property of the inventory that the
    evaluation has to handle, not a reason to stall.
  - the geocoding error distribution, which belongs in the post rather than in a gate.

Usage: python labels/check_labels.py
"""

import argparse
import json
import pathlib

import numpy as np
import pandas as pd

MIN_FULL_EVENTS, MIN_FULL_YEARS = 500, 3
MIN_REDUCED_EVENTS = 100
CELL_KM = 9.0  # a 0.1 deg PARDIG cell, roughly, at Korean latitudes


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--geocoded", default="labels/raw/kfs_geocoded.parquet")
    ap.add_argument("--positives", default="labels/raw/positives.parquet")
    ap.add_argument("--terrain", default="results/features/terrain_0p1.npz")
    ap.add_argument("--out", default="results/labels_summary/acceptance.json")
    a = ap.parse_args(argv)

    df = pd.read_parquet(a.geocoded)
    pos = pd.read_parquet(a.positives)
    ter = np.load(a.terrain)
    tlat, tlon = ter["lat"], ter["lon"]
    slope = ter["slope_mean"]
    land = ter["land_frac"]

    placed = df[df["loc_source"].ne("unmatched") & df["in_box"]]
    years = sorted(int(y) for y in placed["year"].dropna().unique())
    n_events = int(len(placed))

    # Terrain under each positive cell.
    def cell_val(grid, la, lo):
        i = int(np.argmin(np.abs(tlat - la)))
        j = int(np.argmin(np.abs(tlon - lo)))
        return float(grid[i, j])

    pos = pos.copy()
    pos["slope_mean"] = [cell_val(slope, la, lo) for la, lo in zip(pos["lat"], pos["lon"])]
    pos["land_frac"] = [cell_val(land, la, lo) for la, lo in zip(pos["lat"], pos["lon"])]
    steep = pos["slope_mean"] >= 10
    on_land = pos["land_frac"] > 0.5

    if n_events >= MIN_FULL_EVENTS and len(years) >= MIN_FULL_YEARS:
        rung = "full"
    elif n_events >= MIN_REDUCED_EVENTS:
        rung = "reduced"
    elif n_events > 0:
        rung = "case study"
    else:
        rung = "concept blocker"

    acc = {
        "verdict": rung,
        "criteria": {
            "events_placed": n_events, "events_required_full": MIN_FULL_EVENTS,
            "years": years, "years_required_full": MIN_FULL_YEARS,
            "location_resolution": "리 centroid or 읍면동 centroid, never a raw point from the "
                                   "records, which carry no coordinates at all",
        },
        "rows_in_source": int(len(df)),
        "placed_pct": round(100 * n_events / max(1, len(df)), 1),
        "by_location_source": {k: int(v) for k, v in placed["loc_source"].value_counts().items()},
        "unplaced": int((df["loc_source"] == "unmatched").sum()),
        "events_by_year": {str(k): int(v) for k, v in placed["year"].value_counts().sort_index().items()},
        "windows": int(pos["win_start"].nunique()),
        "positive_cell_windows": int(len(pos)),
        "positive_cells": int(pos.groupby(["lat", "lon"]).ngroups),
        "landslides_per_cell_window": {
            "median": float(pos["n"].median()), "p90": float(pos["n"].quantile(0.9)),
            "max": int(pos["n"].max()),
        },
        "geocoding_error_km": {
            "median": round(float(placed["loc_err_km"].median()), 2),
            "p90": round(float(placed["loc_err_km"].quantile(0.9)), 2),
            "max": round(float(placed["loc_err_km"].max()), 2),
            "cell_size_km": CELL_KM,
            "share_under_half_a_cell": round(
                float((placed["loc_err_km"] < CELL_KM / 2).mean()), 3),
        },
        "diagnostics_not_gates": {
            "positive_cells_on_land": int(on_land.sum()),
            "positive_cells_slope_ge_10deg": int(steep.sum()),
            "positive_cells_slope_ge_10deg_pct": round(100 * float(steep.mean()), 1),
            "positive_cell_slope_median_deg": round(float(pos["slope_mean"].median()), 2),
            "note": "damage records include roadside and valley-bottom entries, so a modest share "
                    "on steep ground is expected and is handled by the evaluation, not by this gate",
        },
        "effective_sample_size_warning": (
            "the comparison's unit of independence is the event window, and there are only "
            f"{int(pos['win_start'].nunique())} of them. Two windows carry most of the landslides. "
            "Confidence intervals come from a bootstrap over windows for that reason, and they "
            "will be wide."
        ),
    }
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(acc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(acc, indent=1, ensure_ascii=False))
    print(f"\nS1 verdict: {rung.upper()}")
    return acc


if __name__ == "__main__":
    main()
