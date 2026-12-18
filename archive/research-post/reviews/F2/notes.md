# Fresh reader F2: what changed

Reader F2 read the rendered preview of blog commit 62545d8. It remembered the promise and said the
cover carries it, but it did not read straight through. It got lost at six points and skimmed from
the Early paragraph through the rule paragraph. The fixes are in blog commit a762916 on
`post/korea-landslide-hazard`
(the unlisted preview; its URL is kept off the repo).

## Changed

- **"It was." opener (lost 1, F1, F5-1):** now "The difference survives." It answers the question
  two sentences earlier, not the setup sentence just before it.
- **Description (lost 6, F5-2):** it said "at 9 km neither can pick the failing spot inside a
  storm", which reads against the across-storm result (AUC 0.840 vs 0.748, clear of zero). It now
  says "inside a 50 km block neither ranks the failing 9 km cells much better than terrain alone",
  as the intro does.
- **Budget fixed first (lost 2, F5-7):** says why it matters. 2% was the hypothesis budget chosen
  before the run (brief H1), so it is reported as it came out, even though on its own it reads as
  "no difference".
- **Harder negatives (lost 3, skim, F5-5):** split in two. One paragraph reads the two IMERG Final
  rows of the figure (negative set: +0.062 to +0.126). The next reads the two Early rows (IMERG
  version: +0.176). The live-feed sentence is gone from this section and moved to the close, where
  it qualifies the recommendation. The "only interval that touches zero" clause now names that
  interval.
- **Rule sentence (lost 4, F5-3):** names the setting (IMERG Final, all negatives) and gives the
  interval +0.262 [+0.108, +0.413] (results.md, rule table). One clause says the rule's gain
  clears zero on every negative set and IMERG version. This puts back the interval F1 cut. F2
  found the sentence was the only number in the post without a setting or interval.
- **COOLR probe (lost 5, F3, F5-4):** "far better" is replaced by the numbers. On one storm day,
  PARDIG's one-day rain gives AUC 0.92 for the ten slide cells against distant cells and 0.78
  against same-block neighbours (blockers.md R8, results/probe/p6_discrimination.json).
- **Drop-in (F4, F5-6):** the heading is now "Worth testing at 9 km, and what finer scale needs".
  The close says "worth testing as a drop-in input". One added sentence says the archive was
  tested and the live 15-minute feed was not. This softens the wording, so it needs no owner call.

## Left, and why

- **Robustness paragraph (skim):** kept. It answers the "two storms carry the records" worry the
  section before raised, and it is four lines.
- **Limits paragraph (skim):** kept, as after F1. The brief requires the training-year overlap,
  the lack of a gauge comparison and the PARDIG disclaimer.
- **CSI 0.51 vs 0.37 without scale (F1 check):** kept. The reader could read it as "better", and
  that is all the intro needs.
- **"That can only be the rain" (F3):** kept. The reader called it defensible, and the rule is
  fitted to nothing.
- **Closing line "a 9 km cell can't see one" (F4):** kept. The reader called it honest. The title
  question stays with D5-11 and F1-1 for Gate B.
- **Cover (F6, expects-from-cover):** passes. The reader suggested a larger red scar and slope
  shading for thumbnails, and noted that the dot grid echoes the 20261215 cover. This joins F1-10
  as an optional redraw for the owner at Gate B.
