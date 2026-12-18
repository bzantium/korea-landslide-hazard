#!/usr/bin/env bash
# One run tag: every evaluation of the post, each in its own process, into results/raw/$RUN_TAG/.
#
# The extraction steps (rain/extract_*.py, static/build_terrain.py) are not rerun here: they pull
# about two hours of data over the network and their outputs in results/features/ are committed
# with provenance. This script reruns everything downstream of them.
#
# Usage: RUN_TAG=cpu-20261217 bash scripts/run_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${RUN_TAG:?set RUN_TAG, e.g. RUN_TAG=cpu-$(date +%Y%m%d)}"
PY=${PY:-.venv/bin/python}
OUT=results/raw/$RUN_TAG
# Numbers that go on the results page must come from committed code (E3-3). ALLOW_DIRTY=1 for
# smoke runs only; the dirty flag is written to results/env.tsv and to every file's _meta.
DIRTY=$(git status --porcelain -- eval rain scripts labels static | wc -l | tr -d ' ')
if [ "$DIRTY" != "0" ] && [ "${ALLOW_DIRTY:-0}" != "1" ]; then
  echo "eval/, rain/, scripts/, labels/ or static/ has uncommitted changes; commit first or set ALLOW_DIRTY=1" >&2
  exit 1
fi
mkdir -p "$OUT"
START=$(date +%Y-%m-%dT%H:%M:%S%z)
cmp() { echo "== $1"; "$PY" eval/run_comparison.py --out "$OUT/$1.json" "${@:2}" > "$OUT/$1.log"; }

# E1, E1b, E5b, E6b, E6c: the pre-registered swap on all negatives, every view
cmp imerg_final_all        --products pardig_utc,imerg_final --negatives all
# E2b: rain-matched negatives, with the product that judges "as wet as an event" named
cmp imerg_final_rm_era5    --products pardig_utc,imerg_final --negatives rain_matched --match-on era5 --views window
cmp imerg_final_rm_imerg   --products pardig_utc,imerg_final --negatives rain_matched --match-on imerg_final --views window
cmp imerg_final_rm_both    --products pardig_utc,imerg_final --negatives rain_matched --match-on pardig_utc,imerg_final --views window
cmp imerg_final_rm_pardig  --products pardig_utc,imerg_final --negatives rain_matched --match-on pardig_utc --views window
# E4b: the ERA5 arm, PARDIG on Korean calendar days against ERA5
cmp era5_all               --products pardig,era5 --negatives all --views window
# E3 with the neutral matching, and E6c against Early
cmp imerg_early_all        --products pardig_utc,imerg_early --negatives all --views window
cmp imerg_early_rm_era5    --products pardig_utc,imerg_early --negatives rain_matched --match-on era5 --views window

# E13b: negative blocks as long as event windows are, then the same without the window total
NL=results/features/neglen
mkdir -p "$NL"
for t in pardig_utc imerg_final era5; do
  echo "== features $t (negatives at event lengths)"
  "$PY" rain/build_window_features.py --daily "results/features/${t}_daily.npz" \
    --labels labels/raw/kfs_15125006.parquet --tag "$t" --out-dir "$NL" --neg-lengths events \
    > "$OUT/neglen_features_$t.log"
done
cmp neglen_all             --products pardig_utc,imerg_final --negatives all --feature-dir "$NL" --views window
cmp neglen_rm_era5         --products pardig_utc,imerg_final --negatives rain_matched --match-on era5 --feature-dir "$NL" --views window
cmp neglen_all_nototal     --products pardig_utc,imerg_final --negatives all --feature-dir "$NL" --views window --drop-features w_total,w_total_pct
cmp neglen_rm_era5_nototal --products pardig_utc,imerg_final --negatives rain_matched --match-on era5 --feature-dir "$NL" --views window --drop-features w_total,w_total_pct
cp "$NL"/*_meta.json "$OUT/"

# E1c: leave-one-window-out jackknife and 5 fold seeds on the primary rows; E5c: the interval on
# the within-storm AUC differences (on the all-negatives row)
rob() { echo "== robustness $1"; "$PY" eval/robustness.py --compare "$OUT/$1.json" --out "$OUT/robust_$1.json" "${@:2}" > "$OUT/robust_$1.log"; }
rob imerg_final_all     --products pardig_utc,imerg_final --negatives all --within-storm --temporal
rob imerg_final_rm_era5 --products pardig_utc,imerg_final --negatives rain_matched --match-on era5 --temporal
rob imerg_early_all     --products pardig_utc,imerg_early --negatives all
rob imerg_early_rm_era5 --products pardig_utc,imerg_early --negatives rain_matched --match-on era5

# E9: the forecast arm (lead 0 is the observed product on the same windows), then E9b
fc() { echo "== forecast $1"; "$PY" eval/run_forecast.py --out "$OUT/forecast_$1.json" "${@:2}" > "$OUT/forecast_$1.log"; }
OBS=results/features/windows_pardig_utc.parquet  # lead 0 on UTC days, as forecasts are initialised
fc fgn          --source fgn     --observed "$OBS"
fc ifs_ens      --source ifs_ens --observed "$OBS"
fc ifs_ens_2022 --source ifs_ens --observed "$OBS" --restrict-to "$OUT/forecast_fgn.json"

# E9b: the lead-time comparison on the agreed metric
echo "== forecast interval"
"$PY" eval/forecast_interval.py --out "$OUT/forecast_interval.json" > "$OUT/forecast_interval.log"

# One row per run tag: what made the files in results/raw/$RUN_TAG/. The code is checked again at
# the end, and any file whose _meta saw uncommitted code marks the whole run dirty (R7-8: run
# cpu-20261217f started clean, its code changed mid-run, and the row said false).
END_DIRTY=$(git status --porcelain -- eval rain scripts labels static | wc -l | tr -d ' ')
if [ "$END_DIRTY" != "0" ] || grep -lq '"git_dirty": true' "$OUT"/*.json 2>/dev/null; then
  DIRTY=1
fi
ENV=results/env.tsv
[ -f "$ENV" ] || printf 'tag\tgit_sha\tgit_dirty\tmachine\tcpus\tpython\tstarted\tfinished\tcommand\n' > "$ENV"
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$RUN_TAG" "$(git rev-parse HEAD)" \
  "$([ "$DIRTY" = "0" ] && echo false || echo true)" "$(uname -m)" "$(nproc)" \
  "$("$PY" -c 'import platform; print(platform.python_version())')" "$START" \
  "$(date +%Y-%m-%dT%H:%M:%S%z)" "RUN_TAG=$RUN_TAG bash scripts/run_all.sh" >> "$ENV"

echo "done: $OUT"
