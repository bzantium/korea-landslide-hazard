# Trim table

The post text is final (blog PR bzantium/bzantium.github.io#112). This table cuts the repo down to
what a reader needs to check and rerun the post, per research-repo's trim guide. Nothing here is
applied on `main` until the owner approves this table and merges the `trim` PR; an agent's approval
does not count. Change a row and the branch is redone.

## Reference trace

Every number, figure and link the post takes from this repo:

| post section | what | file it reads | script that writes it |
|---|---|---|---|
| intro, "The swap catches more" | detection at 1/2/5%, PR-AUC, PARDIG minus IMERG Final; `swap-detection` figure | `results/raw/cpu-20261217h/imerg_final_all.json` | `scripts/run_all.sh` -> `eval/run_comparison.py`; `figures/make_figures.py` |
| "The swap catches more" | leave-one-storm-out and seed checks (smallest gain +0.024) | `results/raw/cpu-20261217h/robust_imerg_final_all.json` | `eval/robustness.py` |
| "Harder negatives, the same answer" | Final and Early rows, rain-matched negatives; `negative-set` figure | `results/raw/cpu-20261217h/imerg_{final,early}_{all,rm_era5}.json`, `robust_imerg_*` | `eval/run_comparison.py`, `eval/robustness.py` |
| "Harder negatives" | LHASA fixed rule, 53.4% to 79.6% | same files, the LHASA v1 rule rows of `views` | `eval/run_comparison.py` |
| "Which storm, not which hillside" | AUC across a storm and in a block, terrain only; `within-storm` figure | `results/raw/cpu-20261217h/robust_imerg_final_all.json` | `eval/robustness.py` |
| "Which storm" | COOLR probe AUC 0.95 and 0.79; linked `docs/figures/nearby-problem.png` | `results/probe/p6_discrimination.json` (reads `results/probe/p3_terrain.json`) | `spikes/p6_discrimination.py`, `spikes/p3_terrain.py` |
| "5,118 records, 24 storms" | 5,118 rows, 4,928 placed, 1.4 km radius, 24 windows, 3,548 in two storms | `results/labels_summary/*.json` | `labels/load_kfs_csv.py`, `labels/geocode_ri.py`, `labels/check_labels.py` |
| "5,118 records" | 226,728 cell-windows, 744 positive, 164 blocks | `results/features/windows_*_meta.json`, `imerg_final_all.json` | `rain/build_window_features.py` |
| "Worth testing at 9 km" | held-out 2024-2025 storms | `results/raw/cpu-20261217h/robust_imerg_final_all.json` (`temporal`) | `eval/robustness.py` |
| links | `docs/results.md`, README `#reproduce`, `docs/figures/nearby-problem.png` | kept in place | `eval/write_results.py`, README |

The README's forecast arm (not in the post) reads `forecast_{fgn,ifs_ens,ifs_ens_2022}.json` and
`forecast_interval.json` in the same run folder, all kept.

## Rows

| path | files | bytes | decision | reason |
|---|---:|---:|---|---|
| `labels/`, `rain/`, `static/`, `eval/`, `figures/*.py` | 17 | 214,528 | keep | the code behind every post number and figure |
| `scripts/run_all.sh`, `scripts/check_secrets.sh` | 2 | 9,654 | keep | run script; secret scan |
| `tests/test_pipeline.py`, `requirements*.txt` | 4 | 8,133 | keep | pipeline test; environments (`requirements-probe.txt` runs the two kept probes) |
| `results/features/` except `forecast_ifs_ens.npz` | 25 | 173,043,418 | keep | committed inputs every rerun starts from, with `_meta` provenance |
| `results/features/forecast_ifs_ens.npz` | 1 | 190,409 | delete | ECMWF ENS values under TIGGE terms (research and education only; R7-9). Not in the post; the README's forecast arm rebuilds it with `rain/extract_forecast.py --source ifs_ens` (about 23 min, anonymous). Its `_meta.json` stays as the provenance record. Keep it instead if the owner confirms the terms allow redistribution |
| `results/raw/cpu-20261217h/` | 46 | 642,734 | keep | the headline run behind `docs/results.md`, the figures and the post |
| `results/raw/cpu-20261217/`, `cpu-20261217c/`, `cpu-20261217e/`, `cpu-20261217f/` | 164 | 1,945,168 | delete | superseded runs on the pre-c34c03d label set; no post number depends on them. Their det@1% (+0.161 [+0.008, +0.458], 746 positives) moves into `results/runs.tsv`, so the "Every run" table keeps it |
| `results/runs.tsv`, `results/env.tsv`, `results/labels_summary/`, `results/secret_scan.json` | 6 | small | keep | run list, provenance, label counts, scan result |
| `results/probe/p6_discrimination.json`, `p3_terrain.json`; `spikes/p6_discrimination.py`, `p3_terrain.py` | 4 | 203,336 | keep | the COOLR probe the post quotes and links (`nearby-problem` figure); p6 reads p3 |
| other `spikes/` (p1, p2, p4, p5, p7-p13, `events_known.py`) and their `results/probe/*.json` | 23 | 263,446 | delete | access and feasibility probes from before the plan; the post links none of them. Their findings stay in the archived brief and notes |
| `docs/results.md`, `docs/known_issues.md` | 2 | small | keep | results page (never archived); known issues |
| `docs/figures/*.png` | 14 | 1,798,107 | keep | written by `figures/make_figures.py`; three are in the post, one is linked, the rest back `docs/results.md` and the README's forecast arm |
| `docs/figures/cover/cover-b.png` | 1 | 236,171 | keep | the chosen cover (same bytes as the blog's `img/posts/20261223/cover.png`) |
| `docs/figures/cover/cover-a.png`, `cover-c.png`, `sheet.png` | 3 | 1,702,352 | delete | unchosen cover candidates and their contact sheet; `figures/cover.py` redraws them |
| `docs/brief.md`, `plan.md`, `ledger.md`, `journal.md`, `notes.md`, `blockers.md`, `design.md`, `phase.md`, `phase-demo.md`, `post-draft.md`, `pardig-feedback.md`, `announce.md` | 12 | 261,717 | archive | state files; needed to resume an update to the post |
| `docs/reviews/` | 22 | 183,835 | archive | review rounds P2 to R8 and the fresh readers |
| `docs/trim.md` (this table) | 1 | small | archive | moved last, linked from the PR at its first commit |
| `README.md`, `LICENSE`, `.gitignore` | 3 | small | keep | README gains a "What's here" map and loses links to moved files |

Links that pointed at moved or deleted files: `results/runs.tsv` cites `docs/journal.md` (now
`archive/research-post/journal.md`), the README's Layout names `spikes/` and the state files, and
`eval/write_results.py` says the other runs are "kept". All three are fixed on this branch.
`scripts/run_all.sh` and the code a run's `_meta` records stay byte-identical.

## Counts

| | tracked files | bytes |
|---|---:|---:|
| before | 349 | 180,746,016 |
| deleted | 191 | 4,101,375 |
| archived (moved, not removed) | 35 | 445,552 |
| after (in place, plus `archive/research-post/`) | about 160 | about 176.6 MB |

The clone stays about 220 MB until the owner decides on the history rewrite (R7-3, R7-4): the
deleted files are still in history, and `results/features/` is most of the size either way.
