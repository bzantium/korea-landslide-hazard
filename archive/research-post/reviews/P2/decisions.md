# Plan review P2: decisions

Round 2 of the run (round 1 was the design review D1). 13 gaps: 3 high, 5 medium, 5 low; none
refuted, none dropped. Ledger ids P2-1 to P2-13 in `docs/ledger.md`.

- **P2-1 (high, body): accepted, changes the body.** The turn rests on negatives chosen by one arm's rainfall; plan E2b rematches on ERA5 (primary), IMERG Final and both-agree, H2 is decided on the ERA5 interval and the post names the product, because the headline cannot stand on a set that favours one arm.
- **P2-2 (high, body): accepted, changes the body.** H6's metric is fixed now as the unweighted mean over windows (the window is the unit of independence), which makes H6 false on the saved runs; "Three days ahead" becomes a single-storm case study and E9b adds the interval and the leave-one-out value.
- **P2-3 (high, body): accepted, changes the body.** Plan E1b bootstraps PR-AUC and det@1%/5%; the "no" beat survives only if those intervals include zero, otherwise the reworded promise goes to the owner, because the puzzle must not depend on the choice of budget.
- **P2-4 (medium, body): accepted, changes the body.** Plan E5b reports the per-window ceiling; the hillside section rests on within-block AUC and normalised detection, because raw det@2% inside a window cannot exceed about 0.39.
- **P2-5 (medium, repo): accepted as a repo check.** Plan E6c scores the unfitted v1 rule on every product; one table row, because it is the cleanest fixed-model swap and costs minutes.
- **P2-6 (medium, repo): accepted as a repo check.** Plan E13b reruns E1 and E2b with length-matched negatives and without `w_total`; one sentence, escalated only if H2 moves, because the length mismatch is shared by both arms but shapes the all-vs-matched contrast.
- **P2-7 (medium, repo): accepted, docs corrected now.** H7 and E4 now quote +0.320 [+0.067, +0.582] from the current ERA5 extraction; E4b deletes the stale file and reads one named file.
- **P2-8 (medium, repo): accepted.** E12 parked in `docs/notes.md`, one limitation clause in the ending, S2's B2 marked superseded, because 0.5 h for one repo note does not serve the promise.
- **P2-9 (low, repo): becomes a repo note.** E4b explains the two PARDIG numbers; the KST-UTC bootstrap is declined, because both arms share the UTC days and the paired interval already measures between-product noise.
- **P2-10 (low, repo): accepted.** E14 dropped and the demo-era S4 clauses marked superseded, because the post promises ranking, not probabilities.
- **P2-11 (low, repo): accepted.** E13 parked; E13b is the window check that bears on the turn.
- **P2-12 (low, repo): accepted after checking the file.** The 22-window ENS value (0.733 weighted, 0.646 unweighted) is cited, not rerun.
- **P2-13 (low, repo): accepted.** E15 becomes the Early row's footnote, because a rerun of a secondary arm's 9-day gap does not change any sentence.

Net compute: open work goes from 1.3 to 1.05 CPU hours (E12, E13, E14, E15 out; E1b, E2b, E5b,
E6c, E13b in); plan total about 4.6 CPU hours, USD 0.
