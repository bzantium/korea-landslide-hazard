"""M4: how much of the cell ranking survives when the rain has not fallen yet.

This arm is scored **inside each labelled window**, not against the full negative set, and that is
a deliberate choice rather than a shortcut taken quietly:

  * scoring at a warning budget would need the forecast for all 164 negative windows as well, which
    is about 1,500 more chunk reads and three hours, for a number dominated by whether a storm was
    coming at all. A forecast knows that; so does a weather app.
  * the question worth asking a forecast is the one the observed products already struggle with:
    given that a damaging storm is on the way, does the forecast put the landslide cells at the top
    of that storm's own cells? That is the `within_window` metric the observed arm reports, so the
    two are directly comparable, and lead 0 is simply the observed product.

Reported per lead: AUC within window (weighted by positives), AUC within window-and-half-degree
block, and detection at a 2% budget inside each window.

Usage: python eval/run_forecast.py --source ifs_ens
"""

import argparse
import json
import pathlib
import time

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run_comparison import provenance, track, within_window  # noqa: E402


def frame_for(fc, grid_lat, grid_lon, pos, li):
    """One long table of (window, cell) with the forecast score at lead index `li`."""
    acc = fc["acc1d_mean_mm"][:, :, :, li]
    pex = fc["p_exceed"][:, :, :, li, :]
    ws = fc["win_start"].astype(str)
    we = fc["win_end"].astype(str)
    nw, nlat, nlon = acc.shape
    la = np.repeat(grid_lat, nlon)
    lo = np.tile(grid_lon, nlat)
    rows = []
    for w in range(nw):
        if not np.isfinite(acc[w]).any():
            continue
        rows.append(pd.DataFrame({
            "win_id": f"{ws[w]}_{we[w]}", "win_start": ws[w],
            "lat": la, "lon": lo,
            "f_acc1d": acc[w].ravel(),
            "f_p20": pex[w, :, :, 0].ravel(),
            "f_p50": pex[w, :, :, 1].ravel(),
        }))
    if not rows:
        return None
    df = pd.concat(rows, ignore_index=True)
    key = (df["win_start"] + "|" + df["lat"].round(1).astype(str) + "|"
           + df["lon"].round(1).astype(str))
    df["y"] = key.isin(set(pos["key"])).astype(int)
    df["win_block"] = (df["win_id"] + "|" + (df["lat"] * 2).round().astype(int).astype(str)
                       + "_" + (df["lon"] * 2).round().astype(int).astype(str))
    return df


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="ifs_ens")
    ap.add_argument("--forecast", default=None)
    ap.add_argument("--observed", default="results/features/windows_pardig.parquet")
    ap.add_argument("--labels", default="labels/raw/positives.parquet")
    ap.add_argument("--terrain", default="results/features/terrain_0p1.npz")
    ap.add_argument("--out", default=None)
    ap.add_argument("--restrict-to", default=None,
                    help="another forecast json; score only the windows it covered, so two "
                         "archives with different coverage are compared on the same storms")
    a = ap.parse_args(argv)
    t0 = time.time()
    fpath = a.forecast or f"results/features/forecast_{a.source}.npz"
    out = pathlib.Path(a.out or f"results/forecast_{a.source}.json")

    # Strict load on purpose. The window ids are written as fixed-width unicode by the extractor;
    # an npz that still needs pickle to read is an old file and should be rewritten, not trusted.
    fc = np.load(track(fpath))
    meta = json.loads(pathlib.Path(str(fpath).replace(".npz", "_meta.json")).read_text())
    leads = list(fc["leads"])
    pos = pd.read_parquet(track(a.labels))
    pos["key"] = (pos["win_start"].astype(str) + "|" + pos["lat"].round(1).astype(str)
                  + "|" + pos["lon"].round(1).astype(str))

    ter = np.load(track(a.terrain))
    land_ok = np.isfinite(ter["slope_mean"]) & (ter["land_frac"] > 0.5)

    res = {"source": a.source, "what": meta["what"], "licence": meta["licence"],
           "windows_covered": meta["windows_covered"], "windows_total": meta["windows_total"],
           "windows_skipped": meta["windows_skipped"],
           "realtime": meta["realtime"], "leads": {}}

    # lead 0 is the observed product, restricted to exactly the windows the forecast covers, so
    # the comparison is not between different sets of storms.
    obs = pd.read_parquet(track(a.observed))
    obs = obs[obs["win_kind"] != "negative"].copy()
    obs["win_id"] = obs["win_start"].astype(str) + "_" + obs["win_end"].astype(str)
    obs["key"] = (obs["win_start"].astype(str) + "|" + obs["lat"].round(1).astype(str)
                  + "|" + obs["lon"].round(1).astype(str))
    obs["y"] = obs["key"].isin(set(pos["key"])).astype(int)
    obs["win_block"] = (obs["win_id"] + "|" + (obs["lat"] * 2).round().astype(int).astype(str)
                        + "_" + (obs["lon"] * 2).round().astype(int).astype(str))

    def land_mask(df):
        ii = np.abs(df["lat"].to_numpy(float)[:, None] - ter["lat"][None, :]).argmin(1)
        jj = np.abs(df["lon"].to_numpy(float)[:, None] - ter["lon"][None, :]).argmin(1)
        return land_ok[ii, jj]

    keep_ids = None
    if a.restrict_to:
        keep_ids = set(json.loads(pathlib.Path(a.restrict_to).read_text())["windows_scored"])
        res["restricted_to"] = a.restrict_to
    covered_ids = set()
    for li, lead in enumerate(leads):
        df = frame_for(fc, ter["lat"], ter["lon"], pos, li)
        if df is None:
            continue
        m = land_mask(df) & np.isfinite(df["f_acc1d"].to_numpy(float))
        if keep_ids is not None:
            m &= df["win_id"].isin(keep_ids).to_numpy()
        df = df[m].reset_index(drop=True)
        covered_ids |= set(df["win_id"])
        entry = {}
        for score, nm in [("f_acc1d", "ensemble_mean_24h"), ("f_p20", "P(>20mm)"),
                          ("f_p50", "P(>50mm)")]:
            s = df[score].to_numpy(dtype=float)
            ok = np.isfinite(s)
            ww = within_window(df, s, ok)
            wb = within_window(df, s, ok, group="win_block")
            entry[nm] = {"within_window": ww, "within_block": wb}
        res["leads"][f"{lead}d"] = entry

    obs = obs[obs["win_id"].isin(covered_ids)].reset_index(drop=True)
    obs = obs[land_mask(obs)].reset_index(drop=True)
    entry = {}
    # The observed table may be either PARDIG arm, so the column prefix is read off the file
    # rather than assumed; passing the UTC table and asking for "pardig_" silently produced no
    # observed row at all the first time.
    pre = next((c.split("_w_")[0] for c in obs.columns if "_w_acc1d" in c), "pardig")
    for score, nm in [(f"{pre}_w_acc1d", "observed_acc1d"),
                      (f"{pre}_w_peak1h", "observed_peak1h")]:
        if score not in obs.columns:
            continue
        s = obs[score].to_numpy(dtype=float)
        ok = np.isfinite(s)
        entry[nm] = {"within_window": within_window(obs, s, ok),
                     "within_block": within_window(obs, s, ok, group="win_block")}
    res["leads"]["0d_observed"] = entry
    res["windows_scored"] = sorted(covered_ids)
    res["_meta"] = provenance(argv, t0)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1)[:3000])
    return res


if __name__ == "__main__":
    main()
