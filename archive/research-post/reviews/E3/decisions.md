# Experiment review E3: decisions

Experiment round 1 of Phase 2 (step `exp-review-1`), reviewing run tag cpu-20261217. 11 gaps:
2 high, 5 medium, 4 low (3 of the lows unverified); none refuted, none dropped. Ledger ids
E3-1 to E3-11 in `docs/ledger.md`, in the order of `review.json`.

- **E3-1 (high, code, repo): fixed now.** `eval/write_results.py` reads `results/raw/<tag>/` by name and the page now leads with the swap on every negative set and metric (ERA5-matched primary, PARDIG-matched a labelled side row), with E1b, E5b, E6b, E6c, E9b and E13b; the old "not distinguishable" prose is gone and the post-draft numbers were rechecked, because the page the post links to must back the new headline.
- **E3-2 (high, code, body): fixed now.** One convention everywhere: full-sample point difference with the percentile window-bootstrap interval, named in the table header; brief, plan and post-draft numbers corrected (+0.085 to +0.066, +0.262 to +0.277, +0.175 to +0.146, ERA5 arm +0.320 to +0.339, +0.301 retired), because two statistics for one comparison is a wrong headline number.
- **E3-3 (medium, code, repo): fixed now.** `scripts/run_all.sh` refuses uncommitted code, writes `results/env.tsv` and now also runs the ERA5 and forecast arms; a clean rerun (run tag cpu-20261217c, plan E19) checks every point difference against cpu-20261217 and the meta-less top-level JSONs are deleted, because the committed code must reproduce the quoted numbers.
- **E3-4 (medium, text, body): split.** The unweighted within-group AUC is now primary in results.md and the brief (code, done); the paired window bootstrap on the within-window and within-block AUC differences enters the plan as E5c (0.05 h, round 2); the scoped hillside clause and the "PARDIG ranks better across the footprint" sentence wait for the draft and are written into the brief structure. The owner's promise wording ("which hillside") already means the block scale, so it is not a promise change.
- **E3-5 (medium, text, repo): done now.** The PARDIG paper (arXiv 2611.13941) trains on GPM CORRA through December 2023 and holds out 2024-2025, and the archive is retrospective; results.md and the post-draft state it next to the Early rows, "operationally fair" / "fairer test" is dropped, and the temporal view (2024-2025 test years) is quoted beside it, because a reader who knows PARDIG will ask.
- **E3-6 (medium, experiment, repo): enters the plan as E1c.** Leave-one-window-out jackknife over the 24 windows and 5 fold seeds on E1, E2b and the Early rows, every metric (about 0.15 h, round 2). It passes "Staying on the promise": if a primary row changes sign the "every negative set and metric" wording fails and goes to the owner, otherwise one repo sentence.
- **E3-7 (medium, scope, body): parked.** "Three days ahead" leaves the body: E9/E9b numbers and the lead-time figure stay in results.md, the ending keeps one sentence with the repo link, and the thread is in `docs/notes.md` "Parked threads" for Gate B, where the owner decides whether it returns, because it supports nothing in the 2026-12-17 promise.
- **E3-8 (low, scope, repo): accepted.** The evidence section is cut to about 350 words: E2b and E3 in the body, one combined sentence for E13b and E6c, other matched rows in results.md only.
- **E3-9 (low, code, repo, unverified): fixed now.** `write_results.py` takes `--help`, `--run-tag` and `--out`.
- **E3-10 (low, scope, repo, unverified): accepted.** `validation-views.png` and `detection-by-budget.png` go to the repo only; the swap figure may carry det@1/2/5% and PR-AUC at Phase 3.
- **E3-11 (low, scope, repo, unverified): accepted.** `nearby-problem.png` becomes one sentence with the figure in the repo; the model-vs-rule tie moves to the methods paragraph.

Net: no change to the promise, the cap or the hardware. Round 2 runs E5c and E1c (about 0.15 CPU
hours, USD 0) and reviews them; `exp-review-2` stays open.
