# Review ledger

| id | stage | kind | sev | claim | action | status |
|---|---|---|---|---|---|---|
| D1-1 | design | security | high | The label key travels in the URL query string, and this repo's probe convention writes response and exception text into `results/probe/*.json`, which is tracked, so `$SAFETYDATA_KEY` has a real path into the repo and the agent transcript | One `redact()` helper strips `serviceKey=` from everything the label client prints, raises or writes; nothing the label API returns goes under `results/`; `results/labels/` gitignored; `scripts/check_secrets.sh` enforces it over worktree and history | done (343a7e2 + this round) |
| D1-2 | design | security | high | Beat 3's "the most recent event the records cover" can only be drawn from the KOGL type 3 label inventory, whose points may not be republished, so the beat was either undeliverable or a terms breach | Beat 3 rewritten: COOLR's 159 mapped points for 2023-07-15 are the only point overlay; recent events are shown aggregate-only (events per 시군구 on the day) | done |
| D1-3 | design | security | medium | The Earthdata `.netrc` had no path, no mode and no failure-path cleanup, so the obvious implementation clobbers `$HOME/.netrc` or leaves a password on disk after a crash | Superseded the same day by the owner's actual setup: credentials are in the owner's `~/.netrc` at mode 600 and our code never reads, copies, writes or prints a `.netrc` at all, it passes `curl --netrc` plus a cookie jar in the scratch directory, and the cookie jar is treated as a credential (0600, gitignored, asserted untracked) | done, better than asked |
| D1-4 | design | security | medium | S7's secret-scan clause had no owner: no component, script or command produced it | `scripts/check_secrets.sh` written and run (clean), added to the components table and the safe checks | done |
| D1-5 | design | story | medium | The pitch said "no account for any input" while the labels need a key and the comparator needs an Earthdata login; three statements of the same fact disagreed | Pitch reworded to the accurate form, matching S7 and beat 5 | done |
| D1-6 | design | story | high | Half the pitch rests on IMERG, which has no blocker row, no probe, no volume estimate and no budget line, and the cited CSI numbers are against IMERG **Final** while the design compared **Early** | R18 added, then **closed the same day**: the owner's Earthdata account and a verified OPeNDAP subsetting route make IMERG a real baseline, so Final serves the historical arm, Early the operational one, ERA5 the no-account arm (R20), and the premise now has direct evidence (R22, PARDIG closer on 4 of 5 events). The failure-mode row says dropping the arm would remove the research question, not just a beat | done |
| D1-7 | design | docs | high | After the literature pass, S2/S3/S4/S8 were written in a metric the design had stopped using, and "all three baselines" no longer named anything | S2/S3/S4/S8 restated in the design's own metrics; baselines named explicitly; the component and milestone rows updated to match | done |
| D1-8 | design | story | medium | The 90 seconds open on an empty map: Korea's season is June to September and Gate A is in December | The opening state is decided by month in the design, not at build time: out of season the page opens on the replay with today's quiet map second. P9 measured 0.0 mm/h over Korea, which is the evidence | done |
| D1-9 | design | feature | medium | S1's pass condition included a slope-fraction clause the rescope ladder had no rung for, and it conflated label quality with a geomorphic prior | The slope fraction is now a reported diagnostic in `acceptance.json`, not a pass condition; the gate is count, years and location resolution | done |
| D1-10 | design | scope | medium | The evaluation protocol had outgrown the demo it serves: ten statistical additions, none of them visible in any beat | Split into a shipped core and a parked tail, with the rule "a statistic that changes a decision ships, a statistic that only answers a referee waits". Parked: the EDuMaP duration matrix, the mixed-effects bias model, the fit-near-roads split, the full parameter sweep, leave-watershed-out, 읍면동-day | done |
| D1-11 | design | reliability | high | S5 and beat 1 depend on the PARDIG live store, which no probe had touched, and the specified "read the last 30 days per run" would miss the 60-minute bound | P9 run: the live frame is one global chunk, 1.53 s per Korea crop, so 30 days would be ~73 min. The job now appends to a rolling 30-day store (~37 s per batch). P9 also confirmed a gapless 15-min live series and recorded the real chunk shapes; `p1_access.py` fixed to record chunk shapes too | done |
| D1-12 | design | feature | high | S3 had no spike, no volume estimate, no budget line and no blocker row, and a percentile design needs the comparator's own 10-year distribution | Same as D1-6. The volume question turned out to be request-bound rather than byte-bound (OPeNDAP returns one cell per request), so the budget carries a CPU VM line for the pull and the design records that bulk pulls do not run on this host | done |
| D1-13 | design | scope | high | M3 was ~90% of all money actually spent and loaded with a second experiment whose label set is too clustered to support it | The global COOLR transfer variant and the extraction VM are cut; `M-deep` is one label-efficiency curve, moved after the page ships, on v5e-4, sub-cap cut from $120 to $60, overall cap from $250 to $180 | done |
| D1-14 | design | scope | high | The baseline set had grown to five, and `B4` (NASA's shipped booster) cannot be run faithfully: it needs `gwetprof`, which no component sources, and its licence is unread | `B4` and `model/lhasa_baseline.py` cut and parked; `B2b` trimmed to a single warning-level I-D curve, reported but not a pass condition | done |
| D1-15 | design | feature | medium | `B4` specifically needs GEOS-FP/SMAP profile soil wetness, which has no source and no blocker row; substituting the tank index silently would misrepresent NASA's model | Covered by D1-14: `B4` is gone, and the README and page will say the LHASA comparison is the v1 reimplementation | done |
| D1-16 | design | scope | medium | The whole non-TPU budget and a cloud IAM surface existed to serve a page reachable only on the tailnet | Cloud Run, Cloud Scheduler, the site bucket and the service accounts are parked until going public; the job runs from a timer on this host and writes into the served directory. Trade-off (the job now depends on this machine being up) stated at Gate A | done |
| D1-17 | design | scope | medium | The evaluation matrix was three spatial units x three splits x two leave-region-out variants, two of them needing datasets never sourced | Cell-day and 시군구-day only (the 법정동 code comes with the labels); leave-region-out by 시도 only; watershed and 읍면동 parked | done |
| D1-18 | design | scope | medium | Four static predictors had been added from sources never probed | CGLS-LC100 forest type, the USDA texture class and slope length parked; depth to bedrock kept but demoted to an M1 probe (R18) because soil depth is the top static predictor in every Korean study | done |
| D1-19 | design | reliability | medium | S5 asks for 7 consecutive unattended days but the job was only built in M4 of a two-week plan | The serving timer is stood up at M1 against a stub model so the clock runs in parallel; S5 restated as "reported at Gate B" | done |
| D1-20 | design | reliability | medium | M1's 30 m terrain stack with a flow-accumulation TWI was unprobed, had no library behind it and ran on a 7 GB host | P11 run: 7.9 s and 713 MB per tile, ~4.2 min for Korea, so the stack is fine. TWI is parked for want of a seam-handling library and replaced by a seam-free Laplacian curvature, and the loss is named | done |

**What "done" means here.** This was a design review, so for findings about code that does not exist
yet (D1-1's `redact()` helper, D1-3's credential handling, D1-11's rolling store) "done" means the
requirement is written into `docs/design.md` as a specification a build round must satisfy, not that
it is implemented. `scripts/check_secrets.sh` is the one exception: it exists and runs clean.

## After Gate A, 2026-12-17

| id | stage | kind | sev | claim | action | status |
|---|---|---|---|---|---|---|
| GA-1 | gate-a | scope | high | Owner's decision: this is a small research post, not a demo. Live serving, the hourly timer, the hazard page and the TPU track are out | Cut from `docs/brief.md` and `docs/design.md`: S5, S6, S8, beats 1 and 6, `serve/run_daily.py`, `site/`, `site/measure_load.py`, the tailnet row, `model/train_deep.py`, `M-deep`. Milestones rebuilt as M0-M3 with M4 as the parked bucket. Safety section rewritten for a post (screenshot risk, past-date figures) instead of a live map. Trust boundaries trimmed to the three inputs that remain. Parked in `docs/notes.md` | done |
| GA-2 | gate-a | scope | high | Budget cap USD 180 with a USD 60 TPU sub-cap is withdrawn; the cap is USD 30 | Budget table rebuilt: USD 0 for everything on this machine, USD 10-25 for the one comparator VM, cap USD 30, no TPU line | done |
| GA-3 | post-gate | feature | high | The label verdict was wrong in the pessimistic direction. The 15125006 CSV carries 5,118 rows over 2021-2025, 96% with a 리-level address, and `재난구분` holds 24 event windows | Hazard unit changed from cell-day to **cell-window** throughout the design, with the window feature definition and the negative-window selection rule written out; 15125006 promoted to primary label source; the safetydata.go.kr key demoted to an optional upgrade; S1 restated as measured rather than hoped for; R6 closed and R6b added with the measurements; `labels/load_kfs_csv.py` added to the components | done |
| GA-4 | post-gate | reliability | medium | A 리 address is not a coordinate, and a 리 centroid can sit kilometres from the slope that failed while a PARDIG cell is about 9 km | R24 added (unprobed, on the critical path); `labels/geocode_ri.py` added, which records the source, the licence and the 리 polygon diameter per row; the acceptance test reports the diameter distribution so the post can state the geocoding error instead of hiding it; fallback to 시군구-window if no 리 source opens | done |

## Spend, final

**USD 0.00.** No VM was created, no bucket, no GPU or TPU, and no paid API was enabled. The one
billable item the owner authorised, a small CPU VM in us-east1 for the comparator pulls, turned out
to be unnecessary: every product is reachable from this machine by range request or OPeNDAP
subsetting, and the IMERG credentials therefore never left `~/.netrc`.

What was actually transferred, all anonymous except IMERG:

| input | route | wall time | cost |
|---|---|---|---|
| PARDIG daily, KST and UTC | anonymous Zarr v3 on GCS | 109 s each | 0 |
| Copernicus DEM GLO-30 terrain | `/vsicurl` COG | 162 s | 0 |
| ERA5 | netCDF-3 byte ranges, 2,140 days | 1,244 s | 0 |
| IMERG Final | OPeNDAP hyperslab, 3,653 days | ~2,900 s | 0 |
| IMERG Early | OPeNDAP hyperslab, 3,653 days | 2,352 s | 0 |
| ECMWF ENS forecasts | anonymous Zarr, 234 chunk reads | 1,705 s | 0 |
| WeatherNext 2 forecasts | anonymous Zarr, 69 chunk reads | 791 s | 0 |

Local disk used by `results/features/`: about 150 MB. Peak memory in any single step: roughly
270 MB, one forecast chunk at a time.

## Plan review P2, 2026-12-17

Ids follow `references/state.md`; the table uses the research-post columns. Saved review:
`docs/reviews/P2/review.json`, decisions in `docs/reviews/P2/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| P2-1 | plan | experiment | high | body | The rain-matched negatives behind H2 and the Early rain-matched row were chosen on PARDIG's own rainfall (`ref = products[0]`), which favours PARDIG | yes | Plan E2b: rematch on ERA5 (primary, neutral), IMERG Final, and both-agree; H2 decided on the ERA5-matched interval; the post names the matching product. A zero-crossing result goes to the owner | done (E2b: ERA5-matched +0.135 [+0.053, +0.344]) |
| P2-2 | plan | experiment | high | body | H6 holds only on positive-weighted AUC, which is mostly the 2022-08-08 storm; on the unweighted mean WN2 at 3 d is 0.707 against ENS at 1 d 0.732; ENS at 3 d scores 5 windows | yes | H6 metric fixed as the unweighted mean (plan E9, brief H6): H6 false on saved runs; "Three days ahead" becomes a single-storm case study; E9b adds the interval, leave-2022-08-08-out, ENS 3 d on the same 6 windows or that lead dropped | done (E9b: case study; unweighted -0.025 [-0.177, +0.134]) |
| P2-3 | plan | experiment | high | body | The null holds only at the 2% budget; PR-AUC (0.333 against 0.109) and det@1% (0.617 against 0.456) have no interval | yes | Plan E1b: paired bootstrap for PR-AUC, det@1%, det@5% on E1 and E2b; if an all-negatives interval excludes zero the beat and the promise's "only" change and go to the owner | done (E1b), rule triggered: PR-AUC and det@1% exclude zero on all negatives; promise change to the owner |
| P2-4 | plan | experiment | medium | body | Within-window det@2% is capped near 0.39 by the per-window budget, so 0.131 is not a collapse by itself | yes | Plan E5b: ceiling and normalised detection per row; H4 and the section rest on within-block AUC | done (E5b) |
| P2-5 | plan | experiment | medium | repo | The unfitted LHASA v1 rule, the one truly fixed model, is scored only on PARDIG | yes | Plan E6c: the rule on every product, both negative sets, paired bootstrap; one table row | done (E6c) |
| P2-6 | plan | experiment | medium | repo | Negative blocks are all 3 days while event windows run 1-12 days, and the rain features grow with length | yes | Plan E13b: negatives re-cut to the event length distribution, plus a no-`w_total` variant, on E1 and E2b; one sentence; an H2 flip goes to the owner | done (E13b: H2 holds; H1's null does not) |
| P2-7 | plan | code | medium | repo | `comparison_era5.json` (+0.413) is stale; the current ERA5 extraction gives +0.320 [+0.067, +0.582] in `comparison_era5_arm.json` | yes | Brief H7 and plan E4 corrected now; E4b reads `comparison_era5_arm.json` by name and deletes the stale file. What changed: ERA5 was re-extracted at 18:41 after the 17:43 run | done (E4b: stale file deleted, results.md reads comparison_era5_arm.json) |
| P2-8 | plan | scope | medium | repo | Park E12 (KLES tank index): 0.5 h for one repo note, needs hourly PARDIG | yes | E12 parked in `docs/notes.md`; ending gets "Korea's KLES index was not reproduced here"; brief notes S2's B2/B2b superseded | done (plan E12, notes.md, brief) |
| P2-9 | plan | experiment | low | repo | PARDIG KST (0.830) against UTC (0.779) moves as much as the swap | yes | Repo note in E4b explaining the two PARDIG numbers and that both IMERG arms share the UTC days; the KST-UTC bootstrap is declined (the skeptic showed it is not a between-product noise floor) | done (E4b note in results.md) |
| P2-10 | plan | scope | low | repo | Cut E14 (reliability diagram) and mark the demo-era S4 clauses superseded | yes | E14 dropped; supersede line under the brief's success criteria | done (plan E14, brief) |
| P2-11 | plan | scope | low | repo | Park E13 (window edges +-1 day) | unverified | Parked in `docs/notes.md`; E13b is the window check that matters | done (plan E13, notes.md) |
| P2-12 | plan | scope | low | repo | E9b's 22-window ENS check is already measured | unverified | Checked: `forecast_ifs_ens.json` 22 windows, weighted 0.733, unweighted 0.646 at 1 d; cited, not rerun | done (plan E9b) |
| P2-13 | plan | scope | low | repo | E15 (Early's 9-day gap) can be a footnote | unverified | E15 dropped as a run; footnote on the Early row | done (plan E15) |

## Experiment review E3, 2026-12-17

Round 1 of Phase 2, run tag cpu-20261217. Saved review: `docs/reviews/E3/review.json`, decisions
in `docs/reviews/E3/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| E3-1 | experiments | code | high | repo | results.md was never regenerated from the round-1 raw files: no ERA5-matched rows, no E1b/E5b/E6b/E6c/E9b/E13b, the superseded PARDIG-matched row as "the result", and "not distinguishable" on easy negatives; post-draft repeats old numbers | yes | `write_results.py` reads `results/raw/<tag>/` by name; page rebuilt around the 2026-12-17 promise; post-draft numbers rechecked | done (914c25c, results.md from cpu-20261217c) |
| E3-2 | experiments | code | high | body | Differences mix the bootstrap mean (results.md) and the point difference (brief, plan): +0.085/+0.066, +0.262/+0.277, +0.161/+0.135 | yes | Point difference with percentile interval everywhere, named in the table header; brief, plan, post-draft corrected | done (914c25c; brief, plan, post-draft) |
| E3-3 | experiments | code | medium | repo | No run tag behind results.md: no `results/env.tsv`, meta-less top-level JSONs, round-1 raw files made from uncommitted code | yes | `run_all.sh` refuses dirty code and writes `env.tsv`, runs the ERA5 and forecast arms; clean rerun cpu-20261217c compared with cpu-20261217 (plan E19); top-level JSONs deleted | done (plan E19) |
| E3-4 | experiments | text | medium | body | Within-storm claim uses the weighted within-block AUC with no interval; PARDIG ranks much better across the whole window | yes | Unweighted AUC primary in results.md and brief (done); paired bootstrap on in-window and in-block AUC differences (plan E5c); scoped clause and one footprint sentence at the draft | done (E5c on cpu-20261217e; draft text in blog 229544c, "Which storm, not which hillside") |
| E3-5 | experiments | text | medium | repo | "Operationally fair" Early arm ignores that PARDIG's archive is retrospective and may be trained on the label years | yes | Looked up: CORRA training through 2023, 2024-2025 held out (arXiv 2611.13941); sentence beside the Early rows and the temporal view in results.md and post-draft; "fairer test" dropped | done (914c25c, post-draft) |
| E3-6 | experiments | experiment | medium | repo | Two windows hold 49% of positives and folds use one seed; no check that "every negative set and metric" survives either | yes | Plan E1c: leave-one-window-out jackknife and 5 fold seeds on E1, E2b, Early rows; a sign change goes to the owner | done (E1c, cpu-20261217e: rule holds on all 15 differences) |
| E3-7 | experiments | scope | medium | body | "Three days ahead" supports nothing in the new promise | yes | Parked to the repo with one ending sentence; `docs/notes.md` "Parked threads"; Gate B asks the owner | done (parked; Gate B) |
| E3-8 | experiments | scope | low | repo | The evidence section carries every robustness variant at 600 words | yes | Brief row cut to 350 words: E2b and E3 in the body, one sentence for E13b and E6c | done (brief) |
| E3-9 | experiments | code | low | repo | `write_results.py --help` overwrites results.md | unverified | argparse with `--run-tag` and `--out` | done (914c25c) |
| E3-10 | experiments | scope | low | repo | Seven figures for a small post; validation-views and detection-by-budget are repo results | unverified | Both repo only; swap figure may carry all metrics at Phase 3 | done (post-draft figures) |
| E3-11 | experiments | scope | low | repo | Hillside section has two figures and the model-vs-rule tie | unverified | nearby-problem one sentence, figure in the repo; the tie moves to the methods paragraph | done (brief, post-draft) |

## Experiment review E4, 2026-12-17

Round 2 of Phase 2, run tag cpu-20261217e; fixes ran as cpu-20261217f. Saved review:
`docs/reviews/E4/review.json`, decisions in `docs/reviews/E4/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| E4-1 | experiments | experiment | high | body | IMERG Early's features were broken: `rolling_sum`'s cumsum made acc3d NaN after the first missing day (w_acc3d all NaN, w_acc3d_pct constant), `ari7` counted gaps as zero; the Early rows and H3 were confounded and results.md claimed "nan-aware" | yes | NaN-aware sum, index and percentile base, assert against all-NaN or constant columns, rebuild, full rerun, new Early numbers everywhere | done (f108336, cpu-20261217f, plan E21: +0.168 [+0.030, +0.264], +0.239 [+0.094, +0.394]) |
| E4-2 | experiments | experiment | medium | body | "Both near chance" in a block has no reference point: no terrain-only or rule in-block AUC, no test against 0.5 | yes | in-block AUC for terrain and rule, mean AUC minus 0.5 and product minus terrain with window bootstrap; reword | done (plan E5d; terrain 0.586, PARDIG +0.063 [+0.032, +0.091] over it; "near chance" removed) |
| E4-3 | experiments | experiment | medium | repo | The temporal view, the only answer to PARDIG's training years, is quoted with no interval | yes | window bootstrap and leave-one-window-out on the temporal view, all and ERA5-matched | done (plan E8b; PR-AUC +0.288 [+0.025, +0.384], det@2% includes zero) |
| E4-4 | experiments | text | medium | repo | "The gain comes from the rain, not from the trees" holds only at a fixed budget; on PR-AUC the model beats the rule on 5 of 9 sets; plan E6b stale | yes | sentence computed from intervals in write_results.py; plan E6b, brief H5, post-draft item 6 qualified | done (write_results.py, plan, brief, post-draft) |
| E4-5 | experiments | text | low | repo | "PR-AUC ratios understate" is asserted, not measured; half the features are raw mm | unverified | drop "understate"; keep only that a uniform wet bias cannot change a tree's ranking | done (post-draft) |
| E4-6 | experiments | text | low | repo | Post-draft "both near chance" contradicts results.md and E5c | unverified | use results.md wording | done (post-draft item 5) |
| E4-7 | experiments | code | low | repo | Early meta note copied from Final is false; E15 footnote mixes denominators | unverified | per-product note in extract_imerg.py, Early meta recounted from the npz, E15 reworded | done (extract_imerg.py, meta, plan E15) |
| E4-8 | experiments | code | low | repo | Label and input tables carry no run tag; `results/raw/cpu-20261217/` is a stale partial run | unverified | results.md names them upstream inputs pinned by a4474ee and e1a7e67; README in the stale dir instead of deleting what the plan cites | done (write_results.py, results/raw/cpu-20261217/README.md) |
| E4-9 | experiments | scope | low | repo | The 147.5 mm against 20.6 mm anecdote has no result file behind it | unverified | cut it, keep the no-gauge sentence | done (post-draft) |
| E4-10 | experiments | scope | low | repo | Every plan row is done or parked; more runs would change no sentence; T3 terms line no longer needed in the body | unverified | close the experiments stage; terms line travels with the parked thread | done (this round; post-draft) |

## Draft review D5, 2026-12-17

Round 1 of Phase 3, on blog commit 229544c. Saved review: `docs/reviews/D5/review.json`,
decisions in `docs/reviews/D5/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| D5-1 | draft | code | high | repo | Post links `#reproduce` but README has no such section; `load_kfs_csv.py --csv` and `build_window_features.py` without `--labels` fail; extraction steps for pardig_utc, IMERG Early and per-product windows missing | yes | README "## Reproduce" from committed features, fixed commands, full rebuild block; clean-clone run also fixed Python version and missing requirements | done (dee6ec8, README and requirements commits after it; geocoder made deterministic c34c03d; every number rerun as cpu-20261217h) |
| D5-2 | draft | experiment | medium | repo | Weak in-block AUC blamed on rain resolution alone; village-centre labels (median radius 1.38 km) put some positives in the neighbouring cell, which is the in-block negative | yes | Re-score on low-loc_err positives | dropped (Phase 2 rounds used up; noise hits both products alike, promise unchanged; post names the labels as a second cause; check parked in docs/notes.md) |
| D5-3 | draft | text | medium | repo | "Clearly so on 5 of the 9 negative sets" counts side rows; on the post's sets model-minus-rule PR-AUC includes zero | yes | Cut the clause from the post | done (blog, this round) |
| D5-4 | draft | text | medium | repo | "159 mapped landslides ... the same thing" overstates a 10-cell one-day probe | yes | Reworded: 10 cells, one storm day, 0.92 far against 0.78 neighbours, too few to say more | done (blog, this round) |
| D5-5 | draft | text | medium | body | "Four negative sets" is two sets against two IMERG versions; "9 negative sets" unexplained | yes | "Two negative sets against two IMERG versions make four comparisons"; alt text, figure title and make_figures.py match | done (blog and repo, this round) |
| D5-6 | draft | scope | low | repo | Robustness checks spread over three places | yes | Jackknife paragraph kept (skeptic); rule paragraph trimmed; method note moved to setup | done (blog, this round) |
| D5-7 | draft | text | low | repo | Jackknife sentence reads as refit and as the 2% interval clearing zero | unverified | "Dropping any one storm from the scoring leaves every gain positive" | done (blog, this round) |
| D5-8 | draft | text | low | body | Ending wanders: method recap, forecast aside, ends on licence line, role heading | unverified | Forecast sentence cut, method note to setup, closing paragraph last, content heading | done (blog, this round) |
| D5-9 | draft | text | low | body | +0.261 has no set or comparator; tie appears later | unverified | Named IMERG Final, all negatives; tie as one clause beside it | done (blog, this round) |
| D5-10 | draft | scope | low | repo | Model-vs-rule covered twice though out of scope | unverified | Interval and PR-AUC count cut; one clause kept (D5-9) | done (blog, this round) |
| D5-11 | draft | text | low | repo | "Which hillside" is untestable by design; measured unit is a cell in a 50 km block | unverified | Body argues the hillside point from resolution; title change left to the owner | needs approval (Gate B: title) |
| D5-12 | draft | scope | low | repo | In-block paragraph carries three paired intervals | unverified | Terrain-difference intervals cut; results.md E5d keeps them | done (blog, this round) |
| D5-13 | draft | scope | low | repo | 2% exception stated four times | unverified | Paragraph to two sentences; repeat in negative-set section removed | done (blog, this round) |
| D5-14 | draft | code | low | repo | "Median error 1.4 km" is a modelled radius; geocode_summary note stale | unverified | Post says median radius; note and code comment match the code | done (dee6ec8; local summary note rewritten) |

## Draft review D6, 2026-12-17

Round 2 of Phase 3, on blog commit a8719d1. Saved review: `docs/reviews/D6/review.json`,
decisions in `docs/reviews/D6/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| D6-1 | draft | text | medium | body | Rain-matched negatives called "as wet as a real storm" and "wet look-alikes", but a block qualifies on one Korea-wide ERA5 cell-day at the storms' 10th percentile; most cells in it stay dry | yes | Setup states the Korea-wide match; "wetter blocks", not look-alikes | done (blog ac37883) |
| D6-2 | draft | text | medium | repo | Rule swap +0.262 set beside the model's +0.062 with no levels; "model does no better than the rule" true only on PARDIG | yes | Rule levels 53.4% and 79.6%, four times the model gain, trees lift IMERG to 72.7%, nothing on PARDIG | done (blog ac37883) |
| D6-3 | draft | text | medium | body | TL;DR "inside a storm neither product can tell" contradicts the across-storm +0.092 | yes | TL;DR names the 50 km block; brief promise wording left to Gate B | done (blog ac37883; Gate B: promise wording) |
| D6-4 | draft | text | medium | repo | Drop-in recommendation without PARDIG's latency | yes | One sentence: live feed since 2026, 15-minute frames about 2 h old | done (blog ac37883) |
| D6-5 | draft | text | low | repo | COOLR probe "hints at both effects" but uses mapped positions | unverified | Hints at the instrument only | done (blog ac37883) |
| D6-6 | draft | scope | low | repo | COOLR sentences add a dataset for a hint the post disowns | unverified | One clause, link, no numbers | done (blog ac37883) |
| D6-7 | draft | text | low | repo | "The figure is in the repo" has no link | unverified | Link to docs/figures/nearby-problem.png | done (blog ac37883) |
| D6-8 | draft | text | low | repo | "Record of every landslide" for a declared-disaster damage record | unverified | "Landslide damage records for 2021-2025" | done (blog ac37883) |
| D6-9 | draft | text | low | repo | Ending claims "more of the storms"; unit is the cell-window | unverified | "More of the landslide cells" | done (blog ac37883) |
| D6-10 | draft | figure | low | repo | Unused cover-a/cover-c ship in the post's image folder | unverified | Removed from the post branch; kept in docs/figures/cover/ | done (blog ac37883) |

## F1: fresh reader 1 (cover-loop)

Fresh reader on the rendered preview of blog commit ac37883. Saved: `docs/reviews/F1/reader.json`,
notes in `docs/reviews/F1/notes.md`. Remembered point was the promise; did not read straight through.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| F1-1 | cover | text | medium | body | "Not which hillside" read as a finding; the block test ranks 9 km cells, "where which hillside starts" overstates | yes | Block test described as 9 km cells, a hillside far below; ending "a 9 km cell can't see one"; description scoped to 9 km | done (blog 62545d8; title to Gate B with D5-11) |
| F1-2 | cover | text | medium | repo | Rule paragraph has five percentages; reader skimmed it | yes | One comparison (53.4% to 79.6%, nothing fitted); breakdown stays on results page | done (blog 62545d8) |
| F1-3 | cover | text | medium | body | Rain-matched negatives hard to picture | yes | Defined as storm weeks with no recorded landslide; why harder stated | done (blog 62545d8) |
| F1-4 | cover | scope | low | repo | Event-length check named with no result | yes | Dropped from the post | done (blog 62545d8) |
| F1-5 | cover | text | low | body | Early-vs-Final buried among intervals | yes | Leads with Early, one number, one summary clause | done (blog 62545d8) |
| F1-6 | cover | text | low | body | Intro "exception within noise" ambiguous | yes | "Still ahead, but within noise" | done (blog 62545d8) |
| F1-7 | cover | text | low | body | COOLR probe "hints at the first" ambiguous | yes | "Points to the instrument", result stated | done (blog 62545d8) |
| F1-8 | cover | text | low | body | Motive misses what the author lacked; "better start anyway" oversells | yes | Lack named in motive; "so I worked from this file instead" | done (blog 62545d8) |
| F1-9 | cover | text | low | body | Budget shopping reading of 1%/5% | yes | PR-AUC needs no budget and has the clearest gain | done (blog 62545d8) |
| F1-10 | cover | figure | low | cover | Inset hills don't read as hillsides without alt text | yes | Left; optional redraw to owner at Gate B | open (Gate B) |
| F1-11 | cover | text | low | body | No visible TL;DR block | yes | Left; intro paragraph 3 is the TL;DR (structure.md: optional) | wontfix |
| F2-1 | cover | text | medium | body | Intro opener "It was." reads as "the test was feasible" | yes | "The difference survives." | done (blog a762916) |
| F2-2 | cover | text | medium | body | Description "neither can pick the failing spot inside a storm" contradicts the across-storm AUC 0.840 vs 0.748 | yes | Description scoped to a 50 km block, as the intro | done (blog a762916) |
| F2-3 | cover | text | medium | body | Harder-negatives paragraph mixes negative set and IMERG version; reader skimmed | yes | Split: Final rows (negative set), then Early rows (IMERG version); live feed moved to the close | done (blog a762916) |
| F2-4 | cover | text | low | body | Rule 53.4% to 79.6% has no setting or interval | yes | IMERG Final, all negatives, +0.262 [+0.108, +0.413]; clears zero on every set and version | done (blog a762916) |
| F2-5 | cover | text | low | body | COOLR probe "far better" has no number | yes | AUC 0.92 against distant cells, 0.78 against same-block neighbours, one day, ten cells | done (blog a762916) |
| F2-6 | cover | claim | medium | body | "Drop-in" heading and close oversell an archive-only, partly in-training test | yes | "Worth testing as a drop-in"; archive tested, live feed not | done (blog a762916) |
| F2-7 | cover | text | low | body | "Budget I fixed first" doesn't say why it matters | yes | 2% chosen before the run, so reported as it came out | done (blog a762916) |
| F2-8 | cover | figure | low | cover | Red scar small at thumbnail; dot grid echoes 20261215 cover | yes | Left; joins F1-10 as optional redraw for Gate B | open (Gate B) |
| F3-1 | cover | text | low | body | CSI unexplained for an ML reader | yes | Glossed in one clause | done (blog 193863c) |
| F3-2 | cover | text | low | body | One sentence carries two kinds of negative | yes | Split: in-storm cells without a record, and 164 non-event blocks | done (blog 193863c) |
| F3-3 | cover | text | low | body | Percent and 0-1 differences mixed mid-sentence | yes | Scale stated once in the score paragraph; 1% sentence without parenthesis | done (blog 193863c) |
| F3-4 | cover | text | low | body | Rain-matched cut-off sentence hard to parse | yes | "A storm's worth of rain in one day; nine in ten declared storms peaked above it" | done (blog 193863c) |
| F3-5 | cover | claim | medium | body | COOLR probe "points to the instrument" stronger than one day, ten cells | yes | "Suggests both costs are real; one day and ten cells can't say which is larger" | done (blog 193863c) |
| F3-6 | cover | text | low | body | Early, rule and limits paragraphs read as interval lists; skimmed | yes | Brackets cut where the figure carries them; limits trimmed to four short items plus disclaimer | done (blog 193863c) |
| F3-7 | cover | claim | low | body | "Can only be the rain", "real upgrade" slightly strong | yes | "With nothing fitted, the gain comes from the rain"; close "paid off, on nearly every metric and negative set" | done (blog 193863c) |
| F3-8 | cover | text | medium | body | Title "Not Which Hillside" true by construction; measured claim is 9 km cells in a 50 km block | yes | Left; to Gate B with D5-11, F1-1 (recommend keep, optionally "at 9 km" in subtitle) | open (Gate B) |
| F3-9 | cover | figure | low | cover | Ridge lines read as contours or wind | yes | Left; joins F1-10, F2-8 as optional redraw | open (Gate B) |

## Repo review R7, 2026-12-18

Phase 4 step 1, research-repo review in fix mode, on repo 5ec263a and blog 193863c. Saved review:
`docs/reviews/R7/review.json`, decisions in `docs/reviews/R7/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| R7-1 | repo | reproduce | high | repo | First Reproduce step crashes: data.go.kr serves a zip with a CP949 CSV, loader reads UTF-8 only | yes | Loader reads the zip or CSV, CP949 then UTF-8; output equal to the owner's; README line | done (85e90ff) |
| R7-2 | repo | provenance | high | repo | Label and evaluation-set numbers live only in gitignored results/labels/; "pinned by a4474ee" false; write_results crashes in a fresh clone | yes | Count-only summaries committed in results/labels_summary/; write_results, results.md sentence and licence row fixed | done (85e90ff) |
| R7-3 | repo | publish | high | repo | Home path in 3 tracked files; scratch and tailnet paths in history; secret check blind to paths | yes | Tree paths replaced; check_secrets.sh scans paths and host names; history commits listed | done in tree (85e90ff); history rewrite needs approval (Gate B) |
| R7-4 | repo | publish | medium | repo | 14 blobs over 5 MB, 4 superseded; .git about 219 MB | yes | Release asset plus squash recommended; README states clone size | needs approval (Gate B, with R7-3) |
| R7-5 | repo | code | medium | repo | No pipeline test | yes | tests/test_pipeline.py (features, comparison, results.md, label loader), requirements-dev.txt, README Development | done (85e90ff) |
| R7-6 | repo | provenance | low | body | Post's COOLR AUCs 0.92/0.78 are raw-mm, linked figure plots 0.95/0.79 | unverified | Post quotes the plotted values | done (blog cef914d) |
| R7-7 | repo | code | low | repo | check_secrets.sh skips untracked files, misses hf_/JWT/service-account, caps history at 500; .cache/ not ignored | unverified | All four fixed, .cache/secret-scan.txt written, .cache/ ignored | done (85e90ff) |
| R7-8 | repo | provenance | low | repo | Run f's env row says clean, every _meta says dirty | unverified | README in the run folder; run_all.sh rechecks at the end | done (85e90ff) |
| R7-9 | repo | publish | low | repo | forecast_ifs_ens.npz committed under TIGGE research-only terms | unverified | Trim proposes dropping it unless the owner confirms the terms allow it | done on the trim branch (repo PR #1), waits for the owner |

## Repo review R8, 2026-12-18

Phase 4 step 1, research-repo review in fix mode, second and last repo round, on repo a749b81 and
blog cef914d. Saved review: `docs/reviews/R8/review.json` (IDs and paths redacted), decisions in
`docs/reviews/R8/decisions.md`.

| id | stage | kind | sev | where | claim | verified | action | status |
|---|---|---|---|---|---|---|---|---|
| R8-1 | repo | publish | high | repo | Billing account ID, two project IDs and home-relative paths to other private repos in brief/notes and history; scan blind to them | yes | Replaced with generic wording; scan flags billing-ID shape and ~/ paths; 9875a7c, cd1eb60, 343a7e2 join the rewrite list | done in tree (e51968a); history rewrite needs approval (Gate B) |
| R8-2 | repo | reproduce | medium | repo | Overpass and KOSTAT fetched live and unpinned; "reproduces exactly" holds only with the local cache | yes | Overpass date-pinned, KOSTAT at fe65e05 with sha256; recorded in geocode_summary.json; fresh-source rerun gave equal positives | done (e51968a) |
| R8-3 | repo | provenance | medium | repo | Runs c/e/f report +0.161 on 746 vs h +0.184 on 744 with no explanation; no input hashes; dirty check skips labels/ | yes | inputs_sha256 in _meta, labels/ and static/ in clean checks, run READMEs | done (e51968a) |
| R8-4 | repo | provenance | medium | repo | Discarded runs b, g, cleanclone not kept and not on the results page | yes | results/runs.tsv and "Every run" section with journal numbers; outputs could not be restored | done (e51968a) |
| R8-5 | repo | readme | medium | repo | phase-demo.md placeholder; design.md names unbuilt scripts and a false eval/report.py claim | yes | design.md pre-rescope banner and claim fixed; phase-demo.md closed in place; moves wait for trim | done (e51968a) |
| R8-6 | repo | code | low | repo | Secret scan dirties a fresh clone and fails on history without warning | unverified | No timestamp in secret_scan.json; README says the history check fails until the rewrite | done (e51968a) |
| R8-7 | repo | readme | low | body | "18 more landslides per 100" and "records caught" use the wrong unit | unverified | Cell-window wording in README and post | done (e51968a, blog 386d428) |
| R8-8 | repo | code | low | repo | build_terrain.py writes meta to the committed path whatever --out is | unverified | Meta written next to --out | done (e51968a) |
| R8-9 | repo | readme | low | repo | results.md says all window files were rebuilt at f108336 | unverified | Per-file commit from git on the results page | done (e51968a) |
| R8-10 | repo | reproduce | low | repo | plotkit and probe packages unpinned | unverified | plotkit at 5091ac7, probe packages pinned to the .venv | done (e51968a) |
| R8-11 | repo | publish | low | repo | Unlisted workers.dev preview URL committed in journal and F notes; not scanned | unverified | Replaced in the tree; scan flags workers.dev hosts; 25bc8b5, 20dc8b3, e376e80 to the rewrite list; preview down after publish at Gate B | done in tree (e51968a); history and takedown at Gate B |
