# Fresh reader F3: what changed

Reader F3 read the rendered preview of blog commit a762916. It remembered the promise and said the
cover carries it, but it did not read straight through. It got lost at six points and skimmed the
Early and rule paragraphs and the limits paragraph. The fixes are in blog commit 193863c on
`post/korea-landslide-hazard`
(the unlisted preview; its URL is kept off the repo).
F3 is the third and last reader of the loop.

## Changed

- **CSI (lost 1, F1, F5-3):** glossed in one clause: hits over hits, misses and false alarms;
  1 is perfect.
- **Two kinds of negative (lost 2):** the sentence is split. Negatives come from two places: the
  cells of each storm where no record fell, and the 164 non-event blocks.
- **Percent and 0-1 scale (lost 3):** the scale note moved to the score paragraph, once
  ("+0.18 is 18 more landslides caught per 100"). The 1% sentence is now 64.4% against 46.0%,
  then +0.184 [+0.024, +0.506], with no parenthesis.
- **Rain-matched cut-off (lost 4):** "the peak day of the mildest tenth" is now "a storm's worth
  of rain in one day. The cut-off is low: nine in ten declared storms peaked above it"
  (results.md: 10th percentile of event-window wettest cell-day on ERA5).
- **COOLR probe (lost 5, F3, F5-2):** "points to the instrument" is now "suggests both costs are
  real", with "one day and ten cells can't say which cost is larger". The 0.92 and 0.78 stay
  (blockers.md R8). The reader's 0.65 against 0.78 comparison is not written in. The 0.65 is the
  model over all storms and the 0.78 is one-day rain on one day, so the two are not the same
  measurement.
- **Side-check intervals (skim, F5-4):** the Final-rows paragraph, the Early paragraph and the
  rule paragraph drop their bracketed intervals. The figure and its alt text carry them. The rule
  keeps "the gain clears zero on every negative set and IMERG version".
- **"Can only be the rain" (F3):** now "With nothing fitted, the gain comes from the rain."
- **Limits paragraph (skim, F5-4):** trimmed to four limits, one short sentence each, plus the
  disclaimer. The IMERG-is-an-algorithm clause, the archive years and the held-out PR-AUC
  interval are cut (they are in results.md). Every item the brief's ending row requires stays:
  gauges, KLES not reproduced, training years, disclaimer.
- **"Real upgrade" (F4):** the close now says "the better rain map paid off: with the same model,
  on nearly every metric and negative set". This matches the one 2% interval that touches zero.

## Left, and why

- **Title "Not Which Hillside" (lost 6, F4, F5-1):** left for Gate B with D5-11, F1-1. The
  recommendation for the owner: keep the title, and add "at 9 km" to the subtitle if the owner
  wants the scale on the page header. The description already says 9 km cells inside a 50 km
  block. The title is the promise, so the owner decides.
- **Closing line "a 9 km cell can't see one" (F4):** kept. It now states the scale limit, not a
  finding, and it leads into what finer scale needs.
- **Limits after the takeaway (F5-4):** not moved. The brief's ending row puts limits beside what
  would help, and a close that ends on caveats reads worse. Trimming answered the skim.
- **Why the author cares about Korea (F2):** not added. The reader called it acceptable. The task
  rules say not to add material because a reader asked.
- **No TL;DR block (F5-5):** wontfix, as F1-11. Intro paragraph 3 does the job.
- **Cover ridges read as contours (F6):** joins F1-10 and F2-8 as an optional redraw for Gate B.
