# Fresh reader F1: what changed

Reader F1 read the rendered preview of blog commit ac37883. It remembered the promise and said the
cover carries it, but it did not read straight through: it skimmed from the IMERG Early paragraph
through the rule paragraph. The fixes are in blog commit 62545d8 on `post/korea-landslide-hazard`
(the unlisted preview; its URL is kept off the repo).
Most fixes are cuts.

## Changed

- **Intro, the exception (lost 1, F5-6):** now says PARDIG is "still ahead, but within noise" at that
  one budget. The in-block clause now says "neither ranks the failing 9 km cells much better than
  terrain alone".
- **Rain-matched negatives (lost 2):** rewritten so a reader can picture them. These are blocks
  where some cell got a day at least as wet as the peak day of the mildest tenth of declared storms
  (results.md: the 10th percentile of event windows' wettest cell-day), "weeks when a real storm hit
  somewhere in Korea and no landslide was recorded". The section also says why they are harder:
  they are harder where the rain fell, not everywhere.
- **Early vs Final run (skim):** the paragraph now leads with Early, the version a warning service
  can use. It keeps one Early number (+0.176, nearly three times the gain over Final) and a
  one-clause summary that the 2% interval above is the only one of the 16 that touches zero. The
  rain-matched Early number stays in the figure and its alt text.
- **Rule paragraph (lost 4, F5-3, F5-4):** cut to one comparison. With nothing fitted, the rule
  rises from 53.4% to 79.6% when PARDIG is swapped in, so the gain is the rain's. The rule's
  +0.262 interval, the "four times" ratio and the trees' 72.7%/78.9% levels are gone from the post
  and stay on the results page. The event-length check was named there without a result, so it is
  dropped from the post and stays on the results page (all 8 intervals clear zero). This reverses
  part of D6-2, which had added the rule's levels. The ledger keeps D6-2's concern: the post no
  longer says "the model does no better than the rule".
- **Scale framing (lost 6, F5-1, F4-2, F5-2):** the block test is now described as ranking "the
  9 km cells inside one half-degree block ... as fine as a 9 km grid can be asked to go; a
  hillside is far below it". The phrase "which is where 'which hillside' starts" is gone. The
  ending now reads "a 9 km cell can't see one" in place of "at 9 km, no rain map can".
  The description is now "at 9 km neither can pick the failing spot inside a storm".
- **COOLR probe sentence (lost 5, F5-5):** "hints at the first" is replaced by "points to the
  instrument: even with true positions, rain told the slide cells from distant cells far better
  than from their neighbours" (p6: 1-day AUC 0.92 far against 0.78 same tile).
- **Motive (F2, F5-8):** it now names what was missing. The author had open data, a desktop with no
  accelerator, and no open Korean inventory with real positions.
- **Struggle overstatement (F3):** "this file turned out to be the better start anyway" is now
  "so I worked from this file instead". The 2% paragraph now ends on the fact that PR-AUC needs no
  budget and has the clearest gain, which answers the budget-shopping reading. The old line about
  checking a budget's neighbours is gone.

## Left, and why

- **Title "Not Which Hillside" (F5-1):** kept. It is the hook, and the body and description now say
  plainly that the test reaches 9 km cells, not hillsides. Whether a title can claim a scale the
  test never reached goes to the owner at Gate B with D5-11. Recommendation: keep the title,
  because the body now carries the scale honestly.
- **No TL;DR block (lost 7, F5-7):** left as is. structure.md treats a TL;DR as a tool for posts
  where the reader can act on a result, and intro paragraph 3 already does that job. The brief's
  "TL;DR" (D6-3) refers to that paragraph.
- **Held-out years in the close (F4-1):** not repeated. The limits paragraph states it, and "worth
  trying as a drop-in" is already a hedged recommendation. Adding it again would grow the caveats
  section the reader already skimmed.
- **Limits paragraph (skim):** kept. It holds the training-year overlap, the lack of a gauge
  comparison and the PARDIG disclaimer, which the brief requires. It is one paragraph.
- **Cover hills (F5-9):** left. The reader still said the cover carries the point, and the
  hillside half lands once the title says it. Redrawing the ridges is a cover change; it goes to
  the owner as an optional touch.
- **No standalone hook line (F1):** the opener is a fact inside a paragraph, and the reader said
  its number is set up. No change.
