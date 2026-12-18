# Journal

## Round 1: Phase 0 and Phase 1 (design), step design-review, 2026-12-17

- **Built:** repo, `.gitignore` (secrets from the first commit), probe venv
  (`requirements-probe.txt`, Python 3.15), state files, eleven probes under `spikes/` (p1-p11) with outputs in
  `results/probe/`, and `scripts/check_secrets.sh`. No milestone code yet, by design: Phase 1.
- **Scenario runs:** none (design phase).
- **Spend:** $0. Nothing billable created; every probe reads public data anonymously.
- **Blockers:** R1-R21 in `docs/blockers.md`. Three are open and matter: **R6** (the Korean label
  source's year coverage, which needs a free safetydata.go.kr key the owner must get), **R18** (the
  comparator arm's volume and route, which cannot be probed without an Earthdata account) and **R8**
  (rainfall cannot localise within a 0.5 deg tile, now a design constraint rather than a surprise).
- **Review:** design review D1, four lenses as subagents (the Workflow tool is unavailable in this
  session). 20 findings, 7 high, 13 medium, 0 dropped, all 20 acted on this round; ids D1-1..D1-20 in
  `docs/ledger.md`, method and verdicts in `docs/reviews/D1/verdicts.md`. Skeptic subagents did not
  run; verification was the session's own file checks plus three new probes.
- **Decisions:**
  - Dropped the Forest Service 산사태위험지도 (data.go.kr 15074817) from the design entirely, on the
    owner's 2026-12-17 decision: the portal attachment is empty and the only live route is a
    rendered-image map service. Every static predictor is now derived from Copernicus DEM,
    WorldCover and SoilGrids instead, which makes "no account for any predictor" a feature.
  - Switched the primary label source from data.go.kr 15125006 / 15074816 to safetydata.go.kr
    `DSSP-IF-00134`, because 15125006's confirmed column list has no date beyond the year and no
    coordinates, so it cannot drive a rainfall-triggered model at all.
  - Made the label acceptance test the first blocking gate (S1) with a four-rung rescope ladder, so
    the build cannot drift into modelling on labels that do not support it.
  - Dropped global self-supervised pretraining on the 9 TB PARDIG record as the headline. The
    comparable evidence (Prithvi-EO-2.0-600M ties a plain U-Net on landslide detection; ClimaX
    pretraining gains 3-4%; PANGAEA finds geospatial foundation models do not consistently beat a
    supervised U-Net) puts the expected effect an order of magnitude below the 6-18% swing that
    spatial versus random cross-validation alone produces. TPU work is now one gated, optional
    experiment reported as a label-efficiency curve, with a sub-cap.
  - Made the page show a **relative** hazard ranking rather than an absolute probability, because
    P6 shows the inputs do not support a cell-level probability and because a public hazard map in
    a country with an official system should not look like one.
  - Kept the rainfall-swap comparison out of the critical path so nothing before M2 needs an
    Earthdata account, and then, after the review, gave it a no-account fallback so the research
    question itself is never droppable.
  - Dropped the extraction VM from the plan: the Korea PARDIG stack is about 4 GB decoded over ~120
    tile reads, so it runs locally and the budget falls accordingly.
  - **From the review, the changes that cost something:** cut NASA's shipped LHASA booster as a
    baseline (it needs a soil-moisture input we do not source, so running it would misrepresent it);
    cut the global COOLR transfer experiment (its years are 2016: 0, 2021: 24, 2025: 0, dominated by
    two countries); cut Cloud Run, Cloud Scheduler and the site bucket in favour of a timer on this
    host; cut the TPU sub-cap from $120 to $60 and the overall cap from $250 to $180; moved the TPU
    milestone after the page ships; parked a flow-accumulation TWI for want of a seam-handling
    library, which is a real loss because TWI is one of only two consistently important static
    predictors in Korean work.
  - **Found a no-account fallback for the research question.** The pitch's second half rested on
    IMERG, which needs an Earthdata account nobody has yet, and the design had quietly pre-authorised
    dropping it. ERA5 `total_precipitation` from Google's public ARCO store is anonymous, is a
    published PARDIG benchmark, and was verified in P10, so the swap can be measured either way.
  - **Measured the three things reviewers said were guesses.** The live store (P9: one global chunk
    per frame, 1.53 s per Korea crop, a gapless 15-min series, so a 30-day re-read would be 73
    minutes and the job must append to a rolling store); the comparator (P10); and the 30 m terrain
    build (P11: 7.9 s and 713 MB per tile, 4.2 minutes for Korea).

  - **IMERG access arrived mid-round and upgraded the design** (owner, 2026-12-17). The account
    exists, credentials are in the owner's `~/.netrc` at mode 600, and OPeNDAP subsetting works, so
    one request returns one cell and no global granule is ever downloaded. IMERG is now a real
    baseline rather than an optional extra, R18 is closed, and the secrets rule changed for the
    better: we write no `.netrc` at all, we pass `curl --netrc` and a cookie jar and never read the
    owner's file. Bulk pulls go on the GCP VM, not this host, so the budget gains a $10-25 VM line.
  - **The premise now has direct evidence, with caveats** (R22). Over five Korean disasters PARDIG
    is closer to observed than IMERG Final on four and much less damped at the peak, but n = 5, the
    comparison is a point gauge against a 10 km cell, the observed figures are press values not yet
    checked against KMA stations, and PARDIG was trained partly to fix satellite bias. Supporting,
    not proving. Note the two probes use different conventions, which is recorded in R22: the owner's
    spike takes the UTC day and the nearest cell, P2 takes the KST day and a 3x3 maximum, and the two are not
    comparable until the window is matched: P2's 223 mm is the **3-day** 3x3 maximum, while on the
    same 1-day basis P2 reads 45.7 mm at the nearest cell, below the spike's 61 mm rather than above
    it. Caught by the cross-check agent after I had written the wrong explanation into R22 twice.
    The design uses the KST day at the nearest cell.

  - **Gate A answered, 2026-12-17: the owner rescoped this from a demo to a small research blog
    post.** Cut: live serving, the hourly timer, the hazard map page, the TPU track. Kept: the one
    question, the label gate, the Yecheon figure and the P6 figure. Cap USD 180 -> **USD 30**, no
    TPU. Deliverables: the post, the private companion repo, the DeepMind feedback draft. KOGL-3
    strict reading and relative-ranking-only accepted as proposed. Repo name unchanged for now.
    Criteria S5, S6 and S8 withdrawn with the scope; S1-S4 and S7 stand. The cut material is parked
    in `docs/notes.md`, not deleted, and the review findings that produced it stay in the ledger.
  - **Then the label picture inverted, which is the bigger news.** The owner downloaded data.go.kr
    15125006 and the main session read the real CSV: 5,118 rows over 2021-2025, 96% with a 리-level
    address, and `재난구분` carrying 24 **event windows** rather than a bare category. The earlier
    verdict, taken from the OpenAPI spec alone, was wrong in the pessimistic direction. Consequences:
    the hazard unit is now a **cell-window** (a positive is a cell with at least one landslide inside
    the window, negatives are other cells in that window plus cells in no-landslide windows), the
    project is **no longer blocked on the safetydata.go.kr key**, and a geocoding step (리 to
    centroid, R24, unprobed) is now on the critical path with its error reported rather than hidden.
    I had written "no date beyond the year" into three files on the strength of a schema. Read the
    file next time.

- **Next:** M0 (labels and geocoding), then M1, M2, M3.

## Round B1, 2026-12-17

- **Approved to build**, same day as Gate A: the rescoped post, cap USD 30, no TPU, one small
  us-east1 CPU VM allowed for the comparator pull and to be deleted straight after.
- **Spend so far:** $0. Then, once the owner has a safetydata.go.kr key, M0 starts with the label
  acceptance test and the ladder verdict before any model is fitted.

## Phase 0, adoption of the research-post phase gates (no step id; prepares plan-review), 2026-12-17

- **What happened:** the owner said on 2026-12-17 to carry this on as a blog post through the
  research-post workflow and to put the repo on GitHub as a private repo. This run started under
  research-demo and was rescoped at Gate A, so it predates the research-post gates. `docs/phase.md`
  was created with `phase_check.py init ... research-post --cycle "initial"` (the brief names no
  part or cycle). The research-demo gate file stays as `docs/phase-demo.md`, unchanged.
- **Ticked:** `gate-a`, evidence `docs/brief.md approved 2026-12-17` (brief, "## Gate A": the owner
  approved the research question as a small research post, cap USD 30, no TPU; build approved the
  same day).
- **Left open, and what each is missing:**
  - `plan-review`: no `docs/reviews/P<n>/`. The only review so far is `docs/reviews/D1/`, the
    research-demo **design** review (round 1 of the run), which is not a research-post plan review
    and is not renamed. There is also no `docs/plan.md`; the plan lives in `docs/brief.md` and
    `docs/design.md`.
  - `exp-review-1`, `exp-review-2` (optional): the experiments have run (results under `results/`,
    `docs/results.md`, figures in `docs/figures/`), but no experiments-stage review exists, so no
    `docs/reviews/E<n>/`. The optional round is neither ticked nor skipped: no journal entry decides it.
  - `draft-review-1`, `draft-review-2` (optional): no blog draft exists yet, only the
    `docs/post-draft.md` spine material; no draft-stage review.
  - `cover-loop`: no cover and no `docs/reviews/F<n>/`.
  - `repo-review`: no `docs/reviews/R<n>/`.
  - `blog-pr`: no blog branch and no PR; `post-branch` in the header is still a placeholder.
  - `gate-b`: not sent.
  - `repo-public` (optional, owner): the repo stays private. The `github` header is a placeholder
    because the repo has no remote yet; the owner's request to push it as a private repo is
    recorded here for the step that does it.
- **Numbering:** round 1 of this run is the design review `D1`, so the next review is round 2
  (e.g. `P2` or `E2`), and a later draft review can never collide with the existing `D1` folder.
  Fresh cover readers start at `F1`.
- **Next:** `plan-review` per `phase_check.py status`; the orchestrator decides how a plan review
  applies to a plan whose experiments have already run.

## Phase 1, steps 1-5 (read, probe, brief, plan, compute; toward plan-review), 2026-12-17

- **Ran:** P13 (`spikes/p13_env.py`, `results/probe/p13_env.json`): 12 cores, 7.9 GB, no
  accelerator. No experiment ran in this step.
- **Compute:** none this step. Plan total about 4.9 CPU hours: 3.2 already spent on E1-E11, 1.3
  open, 0.4 margin. USD 0 of 30.
- **Step 1, read around:** the prior-work list in `docs/brief.md` comes from the Phase 0/1 literature
  pass already in the background section (PARDIG paper, LHASA v1 and v2, Stanley et al. 2025 on
  IMERG V6 against V7, Eu et al. 2025 on KLES, Brunetti et al. 2018). No post on this blog covers
  PARDIG, IMERG, WeatherNext or landslides (grep of `_posts/`), so nothing is repeated.
- **Step 2, probe:** P1-P12 already existed and each is now listed in the brief with what it changed;
  P13 added for the machine itself. No probe contradicts the brief.
- **Step 3, brief:** `docs/brief.md` now opens with the research-post fields (reader, promise, main
  question, prior work, probe results, narrative style, H1-H7 with their falsifiers and the results
  so far, structure table, titles, cover idea, out of scope). The original research-demo brief is
  kept below it as background, unedited; a "Compute cap" line was added to its Gate A section.
- **Step 4, plan:** `docs/plan.md` written in the research-post table form, E1-E18. E1-E11 are `done`
  with their results.md sections; E4b, E6b, E9b, E12 (KLES tank index), E13 (window edges +-1 day),
  E14 (reliability diagram) and E15 (IMERG Early's 9-day gap) are `open`, all `repo`; E16-E18 out.
- **Decisions:**
  - The promise is the answer to the question approved at Gate A, not a new question: the swap
    helps only against rain-matched negatives and inside a storm nothing localises. The lead-time
    result stays one section (Gate A approved one section and one figure), although commit a4474ee
    called it "the result the post should lead with". Making it the headline would change the
    promise, which is the owner's call, so it is not done here.
  - Narrative style: investigation spine (the null, the explanation ruled out, the cause), with the
    lead-time section borrowing the comparison style.
  - KLES (E12) is kept as an open `repo` row rather than dropped: Gate A's S2 names it and it is
    the first baseline a Korean landslide reader asks for. The plan review decides whether it stays.
  - A ground-gauge arm (E18) is out: it needs a KMA key outside the approved inputs. One limitation
    sentence in the post.
- **Next:** plan-review, round 2 (`docs/reviews/P2/`); the run's round 1 was the design review D1.

## Round 2: Phase 1, step plan-review (step 6, plan review P2), 2026-12-17

- **Ran:** no experiment. Read-only checks of saved results: `forecast_ifs_ens.json` (22 windows,
  1 d weighted 0.733, unweighted 0.646), the two ERA5 comparison files (+0.413 stale, +0.320
  current), the 2022-08-08 window's positives (84 rows, centred near 37.4N 127.6E: Seoul,
  Gyeonggi, Gangwon).
- **Compute:** none this step. Plan total about 4.6 CPU hours: 3.2 done, 1.05 open, 0.3 margin.
  USD 0 of 30. By thread: T1 0.85 open, T2 0.1, T3 0.1.
- **Review:** 13 gaps confirmed (3 high / 5 medium / 5 low), 0 refuted. Saved in
  `docs/reviews/P2/` (`review.json`, `decisions.md`); ledger P2-1 to P2-13.
- **Decisions:**
  - P2-1: the turn (H2) will be decided on rain-matched negatives chosen by ERA5's rainfall (E2b),
    not PARDIG's own; the post names the matching product. Rule written into the plan before the
    run.
  - P2-2: H6's metric fixed as the unweighted mean of within-window AUC over windows. On the saved
    runs H6 is false (0.707 against 0.732); "Three days ahead" becomes a single-storm case study
    of 2022-08-08. Not a promise change (the lead-time section is not in the promise), but the
    owner approved that section at Gate A, so it is a Gate A question whether to keep it as a case
    study or cut it.
  - P2-3: E1b bootstraps PR-AUC and det@1%/5%. If an all-negatives interval clears zero, the null
    beat and the promise's "only" fail; that is a promise change and goes to the owner.
  - P2-4 to P2-6: E5b (ceiling), E6c (v1 rule on every product), E13b (window length) added; only
    E5b reaches the body.
  - P2-7: H7 and E4 corrected to +0.320 [+0.067, +0.582]; E4b deletes the stale file.
  - P2-8, P2-10, P2-11, P2-13: E12 and E13 parked (`docs/notes.md`), E14 and E15 dropped; brief
    notes S2's B2/B2b and S4's 시도 split, provenance and reliability diagram as superseded.
  - P2-9: a repo note in E4b; the KST-UTC bootstrap declined. P2-12: the 22-window check is cited.
  - Reread brief, plan, ledger, notes and post-draft together: H2, H6 and H7 now say the same thing
    in every file; the Background section's S2/S4 text is covered by the supersede line.
  - `gate-a` in `docs/phase.md` was ticked from the research-demo Gate A (the rescope). The
    research-post brief, plan and the P2 changes have not been shown to the owner; the Gate A
    message is composed and returned to the orchestrator.
- **Next:** the orchestrator sends the Gate A message; after approval, experiment round 1 starts
  with E2b and E1b (they decide whether the promise stands), then E5b, E9b, E6b, E6c, E13b, E4b.

## Round 3: Phase 2, steps 1-2 (run and read; toward exp-review-1), 2026-12-17

- **Built:** `scripts/run_all.sh` (one run tag, every evaluation downstream of the extractions, into
  `results/raw/$RUN_TAG/`). `eval/run_comparison.py`: `--match-on` (which product judges a negative
  block as wet; several tags must all agree), `--drop-features`, `--views`; the paired bootstrap now
  covers det@1/2/5% and PR-AUC with a weighted O(rows) resample (checked exact against sklearn and
  `detection_at_budget` on replicated rows; reproduces the old E2 interval [+0.074, +0.528]);
  the LHASA v1 rule on every product with model-minus-rule and rule-minus-rule pairs; the oracle
  ceiling in `within_window`; a `_meta` provenance block. `rain/build_window_features.py`:
  `--neg-lengths events` (calendar-based blocks, lengths drawn from the 24 event windows).
  `eval/forecast_interval.py` (E9b). `eval/write_results.py` reads `comparison_era5_arm.json` by
  name and explains the two PARDIG numbers; `results/comparison_era5.json` deleted (E4b).
- **Ran:** `RUN_TAG=cpu-20261217 bash scripts/run_all.sh`, 20:45-20:54 KST, 13 comparison runs,
  3 feature builds, the forecast interval. `forecast_interval.json` rerun once with the observed
  table on UTC days, as the lead-time figure uses (the first pass used KST days and gave an observed
  AUC of 0.791 instead of the figure's 0.824).
- **Compute:** 8.6 min wall plus about 5 min of smoke runs, this machine's CPU, USD 0 of 30. Plan
  total now about 3.75 CPU hours. By thread: T1 nearly all of it, T2 and T3 under a minute each.
- **Read (step 2):**
  - **E1b, H1: the rule fixed before the run is triggered.** On all negatives PARDIG minus IMERG
    Final is PR-AUC +0.224 [+0.035, +0.294], det@1% +0.161 [+0.008, +0.458], det@5% +0.046
    [+0.002, +0.119]; only det@2%, +0.066 [-0.012, +0.239], includes zero. "The first answer was no"
    holds at exactly one budget. The P2 rule says the beat and the promise's "only once the
    question is hard" no longer hold and the reworded promise goes to the owner before the draft.
  - **E13b points the same way.** With negative blocks as long as event windows (104 blocks of 1-12
    days instead of 164 of 3), the all-negatives det@2% difference is +0.158 [+0.056, +0.324];
    without `w_total` +0.324 [+0.079, +0.496]. The near-null at 2% depended on 3-day negatives too.
  - **E6c:** with nothing fitted, the LHASA v1 rule on PARDIG beats it on IMERG Final at every
    budget on every negative set (all negatives det@2% +0.261 [+0.108, +0.414]; Early +0.214).
    The fitted IMERG model closes part of that gap at 2%, which is why the fitted null looked null.
  - **E2b, H2 holds on the neutral judge:** ERA5-matched +0.135 [+0.053, +0.344] (94 negatives
    kept); IMERG-matched +0.353, both-agree +0.377, PARDIG-matched +0.277, all excluding zero.
    Matching on IMERG makes the gap larger, so the original PARDIG matching did not flatter PARDIG.
    Early, ERA5-matched: +0.260 [+0.111, +0.482].
  - **E5b, H4:** in-window ceiling 0.385; PARDIG reaches 0.341 of it, IMERG Final 0.143, terrain
    0.087. In-block ceiling 0.255: 0.289 against 0.263; within-block AUC 0.649 against 0.616 (mean
    over blocks). Inside a storm PARDIG ranks windows' cells better, but at the hillside scale the
    two products are close and both weak: H4 holds.
  - **E6b, H5:** model minus rule is within noise at every budget (all negatives det@2% -0.017
    [-0.094, +0.039]); PR-AUC +0.083 [-0.032, +0.164]. The trees still add nothing a sentence can
    claim.
  - **E9b, H6:** rule verdict "single-storm case study". WN2 at 3 d minus ENS at 1 d: unweighted
    -0.025 [-0.177, +0.134], without 2022-08-08 -0.033, weighted +0.084; that storm holds 63% of the
    positives and WN2 at 3 d wins 3 of 6 windows. Like for like at 3 d (5 windows): +0.039
    [-0.053, +0.134].
  - Nothing looks too good: every large gap traces to IMERG's low PR-AUC (about 0.10 on every
    negative set), which is stable across 13 runs.
- **Decisions:**
  - The main claim did not come out false; it came out **stronger and simpler**: PARDIG beats IMERG
    Final on all negatives too, at every metric except det@2% on 3-day negatives. That breaks the
    promise's structure ("only once the question is hard"), so per the P2 rule this is a promise
    change and goes to the owner. Proposed promise: "Swapping IMERG for PARDIG, with the same model
    and features, raises landslide detection in Korea on every negative set and metric we tried;
    the one exception, det@2% on easy negatives, is within noise. Inside a storm, neither product
    finds the hillside." The investigation spine ("the first answer was no") becomes a short note
    on how one budget nearly hid it.
  - No drafting and no further runs until the owner answers.
- **Next:** the orchestrator asks the owner about the promise; then `exp-review-1` (review round
  E3, `docs/reviews/E3/`).

## Round 3, continued: Phase 2, step 2 (exp-review-1), owner answer on the promise, 2026-12-17

- **Owner's answer (2026-12-17):** option 1, the recommendation. New promise: swapping IMERG for
  PARDIG, with the same model and features, raises Korean landslide detection on every negative
  set and metric tested (the one easy-set 2% budget result is within noise); inside a storm, no
  product finds which hillside fails. Lead with the result; the 2% null becomes a short methods note.
- **Recorded:** `docs/brief.md` Promise, "What this post adds", H1's bracket, narrative style
  (claim and evidence leads; the investigation spine is superseded), the structure's first two
  body rows, a new recommended title and a note that the cover relation changes. `docs/plan.md`
  E1b status. No cap, hardware or run changes.
- **Round 1 state:** every open experiment in `docs/plan.md` is done and read (journal entry above,
  run tag cpu-20261217, 8.6 min CPU, USD 0). Nothing is rerun. Steps 1-2 of Phase 2 are complete.
- **Next:** `exp-review-1` as review round E3 (`docs/reviews/E3/`), run by the orchestrator.

## Round 4: Phase 2, steps 3-5 (exp-review-1), review round E3, 2026-12-17

- **Review:** E3 on run tag cpu-20261217: 11 gaps confirmed (2 high, 5 medium, 4 low; 3 lows
  unverified), none refuted. Saved in `docs/reviews/E3/` with `decisions.md`; ledger E3-1 to E3-11.
- **Fixed now (code):** `eval/write_results.py` reads one run tag by name, quotes the full-sample
  point difference with the percentile window-bootstrap interval (E3-2; the brief, plan and
  post-draft quoted the bootstrap mean in places: +0.085 is +0.066, +0.262 is +0.277, Early +0.175
  is +0.146, ERA5 arm +0.320 is +0.339), leads with the swap on every negative set and metric,
  reports the unweighted within-group AUC first, and takes `--run-tag`/`--out` (E3-1, E3-4 part,
  E3-9). `scripts/run_all.sh` refuses uncommitted code, also runs the ERA5 arm and the forecast
  arm (lead 0 on UTC days), and writes `results/env.tsv` (E3-3). `figures/make_figures.py` reads
  the same tag. Commits 914c25c, be74b73.
- **Ran:** E19, `RUN_TAG=cpu-20261217c bash scripts/run_all.sh` on be74b73, clean, 21:34-21:44 KST.
  All 666 point differences and interval bounds equal cpu-20261217 exactly. A first pass
  (cpu-20261217b, 11.3 min) scored the forecast arm's lead 0 on KST days, unlike the saved
  lead-time files; the script was fixed and that tag discarded. The meta-less top-level
  `results/comparison*.json` and `results/forecast_*.json` are deleted; results.md and the figures
  are regenerated from cpu-20261217c.
- **Compute:** 22 min wall on this machine's CPU (two full runs), USD 0 of 30. Plan total 3.85 CPU
  hours. By thread: T1 nearly all; T2, T3 under a minute each.
- **Decisions:**
  - E3-5 looked up: the PARDIG paper (arXiv 2611.13941) trains on GPM CORRA through December 2023
    and holds out 2024-2025, and the 2016-2025 archive is retrospective. Three of five label years
    are in PARDIG's training period (rain, not landslide labels). "Operationally fair" and "fairer
    test" are dropped; the temporal view (test 2024-2025: det@2% 0.797 against 0.718, PR-AUC 0.391
    against 0.103, no interval) is quoted beside the Early rows. Plan E20.
  - E3-6 enters the plan as E1c (jackknife over windows and 5 fold seeds on the primary rows, 0.15
    h); a sign change on a row whose interval excludes zero goes to the owner.
  - E3-4: the paired interval on the within-window and within-block AUC differences is plan E5c
    (0.05 h). The promise's "which hillside" already names the block scale, so the clause is not
    a promise change; the footprint sentence goes in the draft.
  - E3-7: "Three days ahead" is parked to the repo with one ending sentence (notes.md "Parked
    threads"); Gate B asks the owner whether it returns, since it was approved at Gate A before the
    promise change. Brief structure now about 2,250 words.
  - E3-8, E3-10, E3-11: brief and post-draft trimmed (evidence section 350 words; three figures in
    the body; nearby-problem, validation-views, detection-by-budget and lead-time repo only).
  - The swap figure's generated title still reads the det@2% null; it is redrawn at Phase 3 with
    det@1/2/5% and PR-AUC (E3-10), not now.
  - Main claim not false: on cpu-20261217c, 31 of 32 primary and check intervals exclude zero; the
    one that does not is det@2% on all negatives, as the owner's promise already states.
- **Done rule:** E3-4 (medium, body) and E3-6 are open with plan rows E5c and E1c inside the cap, and
  this was experiment round 1 of 2, so `exp-review-2` stays open.
- **Next:** experiment round 2 runs E1c and E5c under a new run tag, regenerates results.md, then
  review round E4.

## Round 5: Phase 2, steps 1-2 (exp-review-2), experiment round 2, 2026-12-17

- **Code:** `eval/robustness.py` (E1c, E5c); `build_table()` factored out of
  `eval/run_comparison.py` so both score the same rows, fold seed made a parameter (SEED stays the
  reported one); `scripts/run_all.sh` runs the four primary rows; `eval/write_results.py` adds the
  E1c section and the E5c interval. Commit 00fc21d.
- **Ran:** `RUN_TAG=cpu-20261217e bash scripts/run_all.sh` on 00fc21d, clean, 21:48-22:02 KST
  (13.7 min wall, this machine's CPU). Tag `d` was never used. All 12,424 floats in the files
  shared with cpu-20261217c are equal, so every number already on the page is unchanged.
  results.md and the figures are regenerated from cpu-20261217e.
- **Compute:** 13.7 min wall, of which the four robustness rows took 3.5 min. USD 0 of 30. Plan
  total about 4.1 CPU hours; T1 nearly all, T2 under a minute.
- **Read, E1c (jackknife over the 24 event windows, no refit; 5 other fold seeds):** the rule
  fixed before the run holds. All 15 differences whose interval excludes zero stay above zero
  under every one-window drop and every seed; the lowest is det@5% on all negatives at +0.027
  without 2022-09-04 (full +0.046). PR-AUC never drops below +0.175 on any row. The one null,
  det@2% on all negatives (+0.066 [-0.012, +0.239]), stays positive too (jackknife +0.035 to
  +0.083, seeds +0.068 to +0.181): the reported seed gives the lowest of the six det@2% values,
  so the null is not a lucky fold deal in PARDIG's favour. The 2024-09-19 and 2025-08-03 windows
  move det@1-2% most. "Every negative set and metric" survives; one repo sentence at the draft.
- **Read, E5c (paired bootstrap over event windows, all negatives):** in window +0.092
  [+0.044, +0.146] (weighted +0.074 [+0.039, +0.116]); in block +0.033 [+0.005, +0.066]
  (weighted +0.053 [+0.014, +0.097]). The block-scale difference excludes zero, narrowly. The
  promise's "no product finds which hillside fails" still holds in absolute terms (block AUC
  0.649 against 0.616, both weak), but the "near-tie" framing does not: the draft says PARDIG is
  measurably, not usefully, better inside a block. Brief structure row updated; results.md
  prose rewritten from "close to chance" to "weak". Not a promise change: the claim sentence
  stays, only the supporting clause sharpens.
- **Main claim not false.** No question for the owner from this round.
- **Ledger:** E3-6 done; E3-4 has its interval, text waits for the draft.
- **Next:** review round E4 on cpu-20261217e (`exp-review-2`), run by the orchestrator.

## Round 6: Phase 2, steps 3-5 (exp-review-2), experiment review E4, 2026-12-17

- **Review:** E4 on cpu-20261217e, 10 gaps confirmed or kept (1 high, 3 medium, 6 low; 6 lows
  unverified), 0 refuted. Saved as `docs/reviews/E4/review.json` with `decisions.md`; ledger
  E4-1 to E4-10.
- **Ran:** E21 (E4-1 fix), E5d (E4-2), E8b (E4-3). Code f108336: NaN-aware `rolling_sum`, `ari7`
  that leaves a missing earlier day out and rescales, percentile base without missing days, an
  assert against all-NaN or constant feature columns; in-block AUC for terrain and the rule;
  `robustness.py --temporal` and the in-block reference intervals. Window features rebuilt for
  all five products: only `windows_imerg_early.parquet` changes. `RUN_TAG=cpu-20261217f bash
  scripts/run_all.sh` on f108336, clean, 22:14-22:33 KST.
- **Compute:** about 0.45 CPU h this round (rebuild, one 3.4 min smoke run, the 19.4 min rerun).
  USD 0 of 30. Plan total about 4.3 CPU h; T1 nearly all, T2 under 0.1 h.
- **Read, E21:** H3 holds after the fix: PARDIG minus IMERG Early, all negatives det@2% +0.168
  [+0.030, +0.264] (was +0.146), ERA5-matched +0.239 [+0.094, +0.394] (was +0.260); every Early
  interval still excludes zero, E1c rule holds on all Early rows. Every non-Early float in
  cpu-20261217f equals cpu-20261217e, so the Final, ERA5, event-length and forecast numbers stand.
- **Read, E5d:** inside a block every score is above 0.5 (PARDIG 0.649 [0.609, 0.684], IMERG
  Final 0.616, terrain alone 0.586); PARDIG adds +0.063 [+0.032, +0.091] to terrain, IMERG Final
  +0.029 [-0.011, +0.066]. "Near chance" is dropped; the clause becomes "weak, above chance,
  PARDIG measurably but not usefully better at picking the cell". The promise sentence stands
  ("finds which hillside" at 0.65 AUC and 0.29 of the ceiling is still "no"); Gate B shows the
  numbers in case the owner wants the clause softened.
- **Read, E8b:** on 2024-2025 (10 event windows, 305 positives, 168 in one storm) every point
  difference favours PARDIG, but only PR-AUC's interval excludes zero (+0.288 [+0.025, +0.384]).
  The training-years sentence says "favours PARDIG, too few storms to be sure except on PR-AUC".
- **Decisions:** E4-4 to E4-10 fixed in results.md, write_results.py, extract_imerg.py, plan,
  brief and post-draft (details in `docs/reviews/E4/decisions.md`). E4-10: the experiments stage
  closes; new run ideas go to `docs/notes.md` "Parked threads" unless they would flip a primary row.
- **Main claim not false.** No question for the owner from this round.
- **Done rule:** no open high gap, no open medium `body` gap, and this was experiment round 2 of 2:
  Phase 2 is done and `exp-review-2` is ticked with `docs/reviews/E4/`.
- **Next:** Phase 3, write the post draft on the blog branch from `docs/post-draft.md` and
  results.md (cpu-20261217f), then draft review (`draft-review-1`).

## Round 7: Phase 3, step 1 (toward draft-review-1), draft written, 2026-12-17

- **Branch:** `post/korea-landslide-hazard` in its own worktree,
  the blog checkout's sibling folder `bzantium.github.io-korea-landslide-hazard`, from `origin/main` (a86a08a;
  the local `main` checkout has diverged from origin and was left alone). Upstream unset so nothing
  can push to `main` by accident. Name recorded in `docs/phase.md` first (75c8b02).
- **Draft:** `_posts/2026-12-23-korea-landslide-hazard.md`, about 2,000 prose words, claim and
  evidence spine per the brief's structure table (the five sections, titled from this post's
  content). Date set to 2026-12-23 15:00 +0900, after the last scheduled post (12-22); the owner
  picks the real date at Gate B. Title: candidate 0. Tags: PARDIG, Precipitation, Landslides,
  Earth Observation (all new; the blog has none for this field). Blog commit 229544c.
- **Figures** (`figures/make_figures.py`, d0f758c): `swap-detection`, `negative-set` and
  `within-storm` redrawn as differences or AUCs with their 95% window intervals, titles and alt
  text computed from cpu-20261217f (the old ones still carried the superseded "did not move
  detection" title and det@2%-only bars). Copied with dark pairs to `img/posts/20261223/`.
- **Cover:** `figures/cover.py`, three candidates on `docs/figures/cover/sheet.png`, no words on
  any: A contour map under the rain grid with a lit storm block and one scar (moss), B halftone rain
  field with one cell magnified into hillsides under even rain and one scar (sage), C ridgelines
  under one rain band with one scar (clay). None uses the dark blue or off-white of the two previous
  covers (20261218, 20261215). Picked **B** (the one relation, storm found and hillside not, reads
  without words); A and C kept as `img/posts/20261223/cover-a.png`, `cover-c.png` for Gate B.
  `thumb.jpg` written by `scripts/thumbs.py`.
- **Revise passes 1-2 (blog-post step 5):** every number checked against `docs/results.md`,
  `results/labels/*.json` and `p6_discrimination.json` (3,548 = 2,599 + 949 from
  labels_summary.json). Changed in pass 1: "most negative blocks are ordinary days" to "many" (94 of
  164 are rain-matched); "the trees add ranking" to the E4-4 wording (PR-AUC ahead, clear on 5 of
  9 sets); "neighbouring cells got nearly the same rain" cut (not measured); COOLR sentence to the
  P6 numbers; "a still better rain map wouldn't either" to "at 9 km no rain map can" (the
  post-draft's must-survive line); never "near chance". Pass 3 (fresh readers) is the
  orchestrator's cover-loop, not run here.
- **Verify (step 6):** no code blocks. External links resolve (data.go.kr 15125006, arXiv, NASA
  LHASA, the Frontiers DOI); the Wiley and AMS DOIs return 403 to curl (bot block), not 404. The
  two repo links (`docs/results.md`, `#reproduce`) resolve only after Phase 4 pushes the repo and
  its README gains a Reproduce section; flagged for `repo-review`.
- **Left for the owner (Gate B):** the post date; the cover pick; the forecast case study stays
  parked (one sentence, E3-7).
- **Compute:** none. USD 0 of 30.
- **Next:** draft review round 5 (`docs/reviews/D5/`, the next free round number after D1, P2, E3,
  E4), run by the orchestrator on the draft above.

## Round 8: Phase 3, step draft-review-1 (act on D5), 2026-12-17

- **Review:** D5 on blog 229544c: 14 gaps confirmed or kept (1 high, 4 medium, 9 low; 9 lows
  unverified), 0 refuted. Saved in `docs/reviews/D5/` with `decisions.md`; ledger D5-1 to D5-14.
- **Ran:** three full `run_all.sh` passes on this machine: `cleanclone` (scratch clone, README
  block as written), `cpu-20261217g` (discarded, see below), `cpu-20261217h` (now behind
  results.md, the figures and the post).
- **Compute:** about 1.1 h CPU on this machine, USD 0 (total USD 0 of 30). No Colab, no VM.
- **Decisions:**
  - D5-1 (high): README "## Reproduce" (the post's `#reproduce` anchor resolves), fixed commands,
    a rebuild block for every input. Running it from a clean clone exposed three more breaks:
    `uv venv` picking Python 3.10 (pinned xarray needs 3.12 or later; now `--python 3.15`),
    `requirements-probe.txt` missing pandas, pyarrow, scikit-learn, shapely and plotkit (new
    `requirements.txt`), and the worst one, `labels/geocode_ri.py` taking the first matching
    owner out of a set. Its placements followed PYTHONHASHSEED: the committed labels, the clean
    clone and a third run gave 762, 761 and 761 positive cell-windows on different cells; det@1%
    read +0.161, +0.197, +0.181, and the in-block PARDIG-IMERG interval crossed zero in two of
    three. Fixed in c34c03d: the most specific owner wins, and a 구 written in the 읍면도 column is
    a key. Identical output under seeds 0, 1, 12345 and in the clean clone. Everything was rerun
    as cpu-20261217h (760 cell-windows, 744 scored). The promise holds: 15 of the 16 intervals
    across the four comparisons clear zero, the 2% one on all negatives against IMERG Final still
    does not, and the rule check holds on all 15. One body clause changed: inside a 50 km block
    PARDIG minus IMERG Final is now +0.024 [-0.005, +0.059], a tie and no longer "measurably
    ahead". That supports "not which hillside", so it is not a promise change. The brief's H1-H4
    brackets and the structure row carry the new numbers.
  - D5-2 (medium, experiment): not run. Phase 2's two rounds are used up and label noise costs
    both products alike. The post names village-centre labels as a second cause, and the re-score
    is parked in `docs/notes.md`.
  - D5-3, D5-4, D5-5 (medium, text): fixed in the post. The "5 of 9" clause is cut. The COOLR
    probe is now 10 cells on one storm day. The text says "two negative sets against two IMERG
    versions make four comparisons", and the figure title says "comparisons".
  - Lows: D5-6 to D5-10 and D5-12 to D5-14 fixed or trimmed as listed in decisions.md. The
    forecast sentence is cut (D5-8), although the brief's ending row asked for it, because Gate B
    lists the parked thread anyway. D5-11, the title, is left to the owner at Gate B.
  - draft-review-2 stays open (case b). No high or medium gap is open by status, but after the
    review every number in the post changed (cpu-20261217h), one body claim reversed, and the
    ending was restructured. D5-2's check was parked, not run. Phase 3 says round 1 fixes and
    round 2 confirms, and this round found a high gap, so it needs the confirming round.
- **Line check:** the point still fits one sentence (a better rain map catches more Korean
  landslides under the same model, at storm scale and not at hillside scale). Each section moves
  it forward: setup, the swap, harder negatives, the scale where it stops, then the drop-in
  recommendation last.
- **Commits:** repo dee6ec8, the README and requirements commits after it, c34c03d, 8a509ed. Blog 51b72c5, 5587fdb.
- **Next:** draft review round 6 (`docs/reviews/D6/`) on blog 5587fdb, run by the orchestrator.

## Round 9: Phase 3, step draft-review-2 (draft round 2, before review D6), 2026-12-17

- **Phase 2 since D5:** did not run again. The only reruns after D5 were D5-1's fixes
  (cpu-20261217h, deterministic geocoder), which round 8 already carried into the post.
- **Round-1 fixes checked in the draft (blog 5587fdb):** D5-3 ("5 of 9" clause gone), D5-4 (COOLR
  probe as 10 cells on one storm day, 0.92 far against 0.78 neighbours, matching
  `results/probe/p6_discrimination.json` acc1d raw), D5-5 ("two negative sets against two IMERG
  versions make four comparisons", figure title and alt text match), D5-7 (jackknife wording),
  D5-8 (content heading, forecast sentence cut, ends on the recommendation), D5-9 and D5-10
  (+0.261 replaced by the cpu-20261217h rule swap +0.262 with set and comparator named, tie as one
  clause), D5-12 (terrain intervals cut), D5-13, D5-14 (median radius). D5-1: README has
  `## Reproduce`. D5-11 stays for Gate B.
- **Numbers re-verified against `docs/results.md` (cpu-20261217h):** every figure in the post
  (swap table, point values, rule swap, within-storm and in-block AUCs and differences, temporal
  view, jackknife minimum +0.024, label counts 4,928, 226,728, 744, 94, 164, window sizes 2,599 and
  949 from `labels_summary.json`). The three post figures are byte-identical to `docs/figures/`.
  One stale number found and fixed: "+0.184 (16 points" was left from the old +0.161; now
  "18 points" (blog a8719d1).
- **Compute:** none. USD 0 of 30.
- **Next:** draft review round 6 (`docs/reviews/D6/`) on blog a8719d1, run by the orchestrator.
  draft-review-2 is ticked after that review is saved.

## Round 10: Phase 3, step draft-review-2 (act on D6), 2026-12-17

- **Review D6:** 10 gaps, 0 high, 4 medium (verified), 6 low. All fixed in blog ac37883; decisions
  in `docs/reviews/D6/decisions.md`, ledger D6-1 to D6-10.
- **What changed in the post:** rain-matched set described as matched on Korea-wide rain, not
  storm look-alikes (D6-1); rule paragraph gives the rule's own levels and why its gain is four
  times the model's (D6-2); TL;DR names the 50 km block as where skill stops (D6-3); PARDIG's live
  feed and latency stated beside IMERG Early (D6-4); COOLR probe cut to one linked clause about the
  instrument (D6-5 to D6-7); label link text, ending wording (D6-8, D6-9); unchosen cover
  candidates removed from the post branch, kept in `docs/figures/cover/` (D6-10; this replaces
  round 7's note that they sit in `img/posts/20261223/`).
- **For Gate B:** the TL;DR now says "inside a 50 km block" where the owner's promise in brief.md
  says "inside a storm"; the brief is left in the owner's words. D5-11 (title) still open.
- **Line check:** the point fits one sentence: under the same landslide model, PARDIG finds more
  Korean landslide cells than IMERG on every negative set, at storm scale and not inside a 50 km
  block. Setup, the swap, harder negatives, the scale where it stops, limits and the drop-in
  recommendation each move it forward; nothing reads as a detour after the COOLR cut.
- **Done:** this was the last draft round (2 of 2); no high gap remained and every medium is fixed.
- **Compute:** none. USD 0 of 30.
- **Next:** cover-loop (fresh readers on the rendered page).

## Round 11: Phase 3, step cover-loop (act on fresh reader F1), 2026-12-17

- **Reader F1** (rendered preview of blog ac37883): remembered point is the promise, cover carries
  it, but it did not read straight through (skimmed the IMERG Early and rule paragraphs). Saved in
  `docs/reviews/F1/reader.json`; changes and what was left in `docs/reviews/F1/notes.md`; ledger
  F1-1 to F1-11.
- **What changed in the post (blog 62545d8):** the block test is stated as 9 km cells with a
  hillside far below, and the ending no longer generalises ("a 9 km cell can't see one").
  Rain-matched negatives are defined as storm weeks with no recorded landslide. The Early
  paragraph is one number plus a one-clause summary, and the rule paragraph is cut to 53.4% to
  79.6%. The event-length check is dropped from the post, the intro says "still ahead, but within
  noise", and the COOLR clause is clearer. The motive names the missing inventory, and PR-AUC
  answers the budget question.
- **For Gate B:** the title "Not Which Hillside" (with D5-11) and an optional redraw of the
  cover's hills (F1-10).
- **Preview:** the unlisted preview of the post (URL kept off the repo)
- **Compute:** none. USD 0 of 30.
- **Next:** cover-loop, a new fresh reader (F2) on the revised page. cover-loop is not ticked yet.

## 2026-12-17, Phase 3 (post), cover-loop: fresh reader F2

- **Reader F2 (step cover-loop):** read the rendered preview of blog 62545d8. It remembered the
  promise and said the cover carries it, but it did not read straight through. It got lost at
  the "It was." opener, the description's "inside a storm", the mixed negative-set and Early
  paragraph, the rule sentence with no setting and the probe with no number. Saved in
  `docs/reviews/F2/reader.json`; changes and what was left in `docs/reviews/F2/notes.md`; ledger
  F2-1 to F2-8.
- **What changed in the post (blog a762916):** opener "The difference survives."; description
  scoped to a 50 km block; harder negatives split into a Final-rows paragraph and an Early-rows
  paragraph; rule sentence gets its setting and interval; COOLR probe gets AUC 0.92 against 0.78;
  "drop-in" softened to "worth testing", with the untested live feed named; the 2% budget's
  pre-run choice explained.
- **For Gate B:** title (D5-11, F1-1) and an optional cover redraw (F1-10, F2-8).
- **Preview:** the unlisted preview of the post (URL kept off the repo)
- **Compute:** none. USD 0 of 30.
- **Next:** cover-loop, a new fresh reader (F3, the last of three) on the revised page. cover-loop
  is not ticked yet.

## 2026-12-18, Phase 3 (post), cover-loop: fresh reader F3 (last of three)

- **Reader F3 (step cover-loop):** read the rendered preview of blog a762916. It remembered the
  promise and said the cover carries it, but it did not read straight through. It got lost at CSI,
  the two-kinds-of-negative sentence, the mixed percent and 0-1 scales, the rain-matched cut-off,
  the COOLR probe's "points to the instrument" and the title's scale. It skimmed the Early, rule
  and limits paragraphs. Saved in `docs/reviews/F3/reader.json`; changes and what was left in
  `docs/reviews/F3/notes.md`; ledger F3-1 to F3-9.
- **What changed in the post (blog 193863c):** CSI glossed; the negatives sentence split; the
  0-1 scale stated once; the cut-off rephrased; the probe softened to "both costs are real"; the
  side-check intervals cut where the figure carries them; the limits trimmed; "can only be the
  rain" and "real upgrade" scoped to the results.
- **cover-loop ticked.** Three readers ran (F1, F2, F3), the cap. None said it reads straight
  through, but all three remembered the promise and said the cover carries it.
- **Left for Gate B:**
  1. Title "Not Which Hillside" (D5-11, F1-1, F3-8). The measured negative is 9 km cells
     inside a 50 km block. Recommend keeping the title, optionally with "at 9 km" in the
     subtitle.
  2. Optional cover redraw: hills read as contours or wind, red scar small at thumbnail size
     (F1-10, F2-8, F3-9).
  3. The page has not had a reader say "reads straight through" after three readers. F3's
     remaining skims were side checks, and those are now cut.
- **Preview:** the unlisted preview of the post (URL kept off the repo)
- **Compute:** none. USD 0 of 30.
- **Next:** repo-review.

## 2026-12-18, Phase 4 (finish), repo-review: step 1 up to its review

- **Pushed (step repo-review):** created `bzantium/korea-landslide-hazard` on GitHub, **private**,
  and pushed. The local branch was `master`; renamed to `main` because the post links
  `blob/main/...`. 333 tracked files, the largest 36 MB (`results/features/pardig_utc_daily.npz`),
  all under GitHub's 100 MB limit.
- **README (step repo-review):** rewritten per research-repo `references/readme.md`: title on what
  and on what, three sentences with the post link and what the repo is not, results at a glance
  (swap-detection figure light and dark, the four primary rows from `docs/results.md`, best per
  column bold), Reproduce (one block from a fresh clone, plus the input rebuild), Layout, Known
  issues, Acknowledgments, References with the data licence table, License. The README's long
  "What this cannot tell you" list moved to the new `docs/known_issues.md`; the forecast arm is
  one paragraph linking its results section. Added `LICENSE` (MIT, code only). PARDIG's licence
  now reads CC BY 4.0, as in the post.
- **Figures and cover regenerated** with `figures/make_figures.py` and `figures/cover.py`: every
  PNG came out byte-identical to the committed ones, and the post's six figures and `cover.png`
  (cover B) are byte-identical to the repo's copies.
- **Secret check:** `bash scripts/check_secrets.sh` clean (0 hits), before and after the README
  change. A wider manual grep (home paths, mail addresses, tailnet host, password/token/key words)
  found only prose, the `{"token": "anon"}` GCS option, and the post-worktree path in
  `docs/phase.md` and this journal (fine while private; for trim). The committed
  `results/features/windows_*.parquet` carry only window-level landslide counts, no per-record
  or per-cell label, so no KOGL type 3 content is redistributed.
- **Compute:** none. USD 0 of 30.
- **Next:** the orchestrator's repo review (R7) in fix mode with `post` set to
  `_posts/2026-12-23-korea-landslide-hazard.md` in that blog worktree.

## 2026-12-18, Phase 4 (finish), repo-review: R7 acted on (fix mode)

- **Review saved (step repo-review):** `docs/reviews/R7/review.json` (local paths in the reviewers'
  text redacted) and `docs/reviews/R7/decisions.md`; ledger R7-1..9.
- **Fixed (step repo-review), 85e90ff:** loader reads the served zip and its CP949 CSV, equal
  output to the owner's parquet (R7-1); count-only label summaries committed in
  `results/labels_summary/`, results.md sentence fixed and regenerated (R7-2); home paths out of
  the tree, `check_secrets.sh` now scans paths, host names and all history (R7-3, R7-7); pipeline
  test, 2 passed (R7-5); run f explained, `run_all.sh` rechecks dirty state (R7-8). Post: COOLR
  AUCs now 0.95/0.79 as plotted (blog cef914d, R7-6).
- **Waiting for the owner (Gate B):** history rewrite or squash for the paths in 343a7e2, 11b45f6,
  cd1eb60, 9875a7c, be55a4f, 1be254c, a235f2b, e1a7e67, 75c8b02, 635bbd2, fd86932, 5ec263a (and
  85e90ff, which removes them); release asset for the feature files (R7-4). `check_secrets.sh`
  fails on the history paths until then. R7-9 goes to the trim table.
- **Compute:** none. USD 0 of 30.
- **Next:** a second repo review round (R8), since R7 fixed high and medium gaps.

## 2026-12-18, Phase 4 (finish), repo-review: R8 acted on (fix mode), last repo round

- **Review saved (step repo-review):** `docs/reviews/R8/review.json` (account IDs and private paths
  in the reviewers' text redacted) and `docs/reviews/R8/decisions.md`; ledger R8-1..11 (1 high,
  4 medium verified; 6 low unverified, checked by hand).
- **Fixed (step repo-review), e51968a:** account and project IDs and home-relative paths out of
  brief and notes, scan widened to billing-ID shape, `~/` paths and workers.dev hosts, preview URL
  out of the tree (R8-1, R8-11); label sources pinned (Overpass snapshot date, southkorea-maps
  fe65e05 with sha256) and checked from fresh sources: same 16,150 OSM nodes, equal
  `positives.parquet` (R8-2); input hashes in every eval `_meta`, clean checks cover `labels/` and
  `static/`, run READMEs (R8-3); `results/runs.tsv` and an "Every run" section with the discarded
  runs (R8-4); design.md marked pre-rescope, phase-demo.md closed (R8-5); lows R8-6..R8-10.
  Pipeline test 2 passed. Post: cell-window wording (blog 386d428, R8-7).
- **Secret scan:** worktree clean; history fails on the commits listed in R7-3 plus 9875a7c,
  cd1eb60, 343a7e2 (account ID), 25bc8b5, 20dc8b3, e376e80 (preview URL), 85e90ff and e51968a
  (their removal diffs).
- **Compute:** none (one public Overpass query and two GitHub raw fetches). USD 0 of 30.
- **Next:** this was the last repo round. Left for Gate B: history rewrite or squash (R7-3, R7-4,
  R8-1, R8-11), release asset (R7-4), TIGGE file (R7-9, trim), preview takedown after publishing.

## 2026-12-18, Phase 4 (finish), blog-pr: preview, blog PR, announcement draft

- **Preview (step blog-pr):** the branch build at blog 386d428 on the unlisted preview (URL kept
  off the repo). Checked light and dark at 1280 px and at a 390 px phone viewport (mobile
  emulation): no horizontal overflow, the cover and all three figures load and switch with the
  theme, the table of contents shows on desktop. Figure labels are small at phone width but
  readable when zoomed. Screenshots are kept off the repo, with the owner's other previews.
- **Pre-publish checklist (step blog-pr):** no FINAL markers, no middle dots or em dashes, 17 hits
  on the agree/same grep (one point per section, left as is), external links resolve (two DOIs
  answer 403 to scripts, both open in a browser), repo links point at files on main (404 until
  public). Date 2026-12-23 15:00 KST is later than any merge; the scheduled publish job puts it
  live on the date.
- **Blog PR (step blog-pr):** https://github.com/bzantium/bzantium.github.io/pull/112, branch
  `post/korea-landslide-hazard`, not merged. One `/code-review` run (low) returned no findings.
  CI build passed.
- **Announce (step announce):** LinkedIn draft in `docs/announce.md`. No X draft: the owner stopped
  announcing on X (2026-12-14).
- **Compute:** none. USD 0 of 30.
- **Next:** trim as an unmerged repo PR, then Gate B.

## 2026-12-18, Phase 4 (finish), trim: unmerged repo PR

- **Trim (step trim):** https://github.com/bzantium/korea-landslide-hazard/pull/1, branch `trim`,
  not merged. Table at 8ad7224 (`docs/trim.md`), applied in 33b7834, archived in abb3370. 191
  files (4.1 MB) deleted, 35 state files archived, the ENS file (R7-9) deleted with a README
  rebuild line. Verify passed on the branch (pipeline test, worktree scan, results.md regen with
  no diff, links); the full record is in the branch's journal. Merging is the owner's call before
  going public; any change to the post text means redoing it.
- **Compute:** none. USD 0 of 30.
- **Next:** Gate B report.

## Gate B report, 2026-12-18

- **Phase 4 (finish), step gate-b:** Gate B report written from the state files and returned to
  the orchestrator for the owner (Korean). Nothing public, merged or posted.
- **Links:** blog PR https://github.com/bzantium/bzantium.github.io/pull/112 (open, head 386d428,
  CI passed); repo `bzantium/korea-landslide-hazard` private, trim PR
  https://github.com/bzantium/korea-landslide-hazard/pull/1 (open); the unlisted branch preview
  answers 200 (URL kept off the repo).
- **Cover:** B chosen (halftone rain field, one cell magnified into hillsides, one scar); A and C
  in `docs/figures/cover/` with `sheet.png`.
- **Rounds:** 10 review rounds plus Gate A (P2 13 gaps, E3 11, E4 10, D5 14, D6 10, F1 11, F2 8,
  F3 9, R7 9, R8 11). Main catches: ERA5-chosen matched negatives and fixed H6 metric (P2); point
  differences instead of bootstrap means, reproducible run script (E3); NaN handling in IMERG
  Early features and in-block terrain reference (E4); README reproduce block, label-noise cause
  named (D5); TL;DR scoped to 50 km block (D6); readability (F1-F3); served-zip loader, private
  paths and IDs out of the tree, pinned label sources (R7, R8).
- **Compute:** CPU on this machine only, about 4.3 CPU hours in the plan total. USD 0 of 30.
- **Open for the owner:** title (D5-11, F1-1, F3-8; recommend keep, optionally "at 9 km" in the
  subtitle); optional cover redraw (F1-10, F2-8, F3-9); history rewrite or squash and a release
  asset for feature files before going public (R7-3, R7-4, R8-1, R8-11); merge trim PR #1; parked
  forecast case study (E3-7); D5-2 low-loc_err re-score parked; preview takedown after publishing.
- **Announce:** LinkedIn draft in `docs/announce.md`; no X draft (owner stopped X, 2026-12-14).
- **Next:** owner decisions; going public, merging and posting wait for the owner.

- 2026-12-18, Gate B decisions applied: blog PR #112 retitled to the det@1% result (PARDIG 0.644 vs IMERG Final 0.460, all negatives), TL;DR added, WeatherNext 2 lead-time section restored (positive-weighted AUCs, one-storm and equal-weight caveat), lead-time figure retitled from "ENS does not" to a pooled-weighting title; one fresh reader, findings fixed.
- 2026-12-18, owner chose the conservative title ("Same Landslide Model, Better Rain: Google's PARDIG Beats NASA's IMERG on 24 Korean Storms"); description and opening lead with PR-AUC 0.107 to 0.313, det@1% 64%/46% and the 2%-within-noise sentence kept in body and TL;DR; URL unchanged.
- 2026-12-18, owner shortened the blog title to "Google's PARDIG Beats NASA's IMERG at Spotting Korean Landslides"; subtitle carries one landslide model, two rain maps, 24 Korean storms; URL unchanged.
- 2026-12-18, blog PR #112 restructured (flow T3 SCQA, summary S3 bottom line; within-storm limit cut to a short caveat; WeatherNext section framed on lead time; ending returns to July 2025), cover A (v2 cover-1) in the post, one fresh reader, fixes applied.
