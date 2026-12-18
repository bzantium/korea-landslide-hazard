# Draft review D6: decisions

Draft round 2 of Phase 3 (step `draft-review-2`), on blog commit a8719d1
(`_posts/2026-12-23-korea-landslide-hazard.md` on `post/korea-landslide-hazard`). 10 gaps:
0 high, 4 medium (all verified), 6 low (unverified, checked by hand before acting). Ledger ids
D6-1 to D6-10 in `docs/ledger.md`, in the order of `review.json`. All fixed in blog ac37883.

- **D6-1 (medium, text, body): fixed.** The setup now says what was matched: the 94 blocks in which at least one place in Korea got a wettest day at or above the storms' 10th percentile on ERA5, and that most cells in those blocks stay far drier, so they are harder negatives, not storm look-alikes cell by cell. "As wet as a real storm", "wet look-alikes" and "the wet ones" became "wetter blocks/ones". The optional cell-level medians in results.md were not added: the sentence carries no number, and the skeptic's recount (median 8.5 mm against 29.8 mm, before the land filter) backs it.
- **D6-2 (medium, text, repo): fixed.** The rule paragraph now gives the rule's levels (53.4% to 79.6% at 2%), says the rule gain is four times the model's, and why: the trees lift IMERG Final from 53.4% to 72.7% and add nothing on PARDIG (78.9% against 79.6%). Numbers from results.md "Point values".
- **D6-3 (medium, text, body): fixed.** TL;DR now names the scale: across a storm the better map points at the right area; inside a 50 km block neither product can tell which cells will fail. This sharpens the owner's promise wording ("inside a storm, no product finds which hillside fails") to the scale the body measures; brief.md's promise is the owner's text and is left as is, the wording difference goes to Gate B. Section heading "Which storm, not which hillside" stays consistent.
- **D6-4 (medium, text, repo): fixed.** One sentence beside IMERG Early: PARDIG has a live feed since 2026, 15-minute frames about two hours old (results.md, blockers.md R14 and R19, results/probe/p9_live_store.json). The drop-in recommendation stands.
- **D6-5 (low, text, repo): fixed.** The probe uses COOLR's mapped positions, so the post says it hints at the first effect (the instrument) only.
- **D6-6 (low, scope, repo): fixed, partly.** Kept one clause as a link, numbers dropped, per the action's second option; plan E11 calls for one sentence in the post.
- **D6-7 (low, text, repo): fixed.** The clause links docs/figures/nearby-problem.png on GitHub.
- **D6-8 (low, text, repo): fixed.** Link text is "the Korea Forest Service's landslide damage records for 2021-2025".
- **D6-9 (low, text, repo): fixed.** Ending says "more of the landslide cells, and the parts of a storm where slopes fail".
- **D6-10 (low, figure, repo): fixed.** cover-a.png and cover-c.png removed from the post branch; the candidates stay in this repo's docs/figures/cover/ (with sheet.png) for Gate B.
