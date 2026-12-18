# Post draft material

Not the post. The spine, the numbers that carry it, and the lines that must not be softened.
Every difference is the full-sample point difference with the 95% paired window-bootstrap
interval (E3-2), checked against `docs/results.md`.
The post itself gets written with the blog-post skill; this is what it has to work from.

## The question

DeepMind opened PARDIG, which beats NASA's IMERG on precipitation skill. NASA's landslide nowcast
LHASA runs on IMERG. So: hold the landslide model fixed, swap only the rainfall product, and see
whether detection of real Korean landslides improves.

That is a question anyone can check, which is the point. Every input is open and anonymous except
IMERG, which needs a free login. Nothing here cost money.

## The spine

1. **The obvious experiment.** Better rainfall product, same model, more landslides found? The
   setup takes one paragraph and the reader should feel it is obviously worth running.
2. **Building the labels is where the real decisions happen.** 5,118 damage records with no
   coordinates, grouped by the source into 24 declared disaster windows. The windows are not an
   inconvenience, they are the unit of evidence: fold structure, bootstrap, and sample size all
   follow from them. 24 is the real n, not 5,118.
3. **The swap helps.** (Promise changed by the owner, 2026-12-17.) PARDIG minus IMERG Final on
   all negatives, point difference with the 95% window-bootstrap interval: det@1% +0.161
   [+0.008, +0.458], det@5% +0.046 [+0.002, +0.119], PR-AUC +0.224 [+0.035, +0.294]. At det@2%,
   +0.066 [-0.012, +0.239] is within noise: two sentences on how that one budget, the one picked
   first, nearly hid the result. Point values PARDIG 0.779, IMERG Final 0.713 at 2%; PR-AUC 0.333
   against 0.109.
4. **On every negative set.** Negatives rain-matched on ERA5 (neither arm judges): det@2% +0.135
   [+0.053, +0.344]. Against IMERG Early, the product LHASA runs on: +0.168 [+0.030, +0.264] on all
   negatives, +0.239 [+0.094, +0.394] ERA5-matched (cpu-20261217f, after the E4-1 gap fix). One combined sentence with a repo link for the
   event-length negatives (E13b) and the unfitted LHASA v1 rule on each product (E6c, +0.261
   [+0.108, +0.414]). Matching on either product's own rain is a results.md side row only.
5. **Which storm, not which hillside.** Inside a half-degree block within a storm, unweighted mean
   AUC is 0.649 for PARDIG and 0.616 for IMERG Final (weighted 0.686, 0.633), with terrain alone,
   no rainfall, at 0.586: weak, above chance, and PARDIG measurably but not usefully better at
   picking the cell (it adds +0.063 [+0.032, +0.091] to terrain; IMERG Final +0.029, interval
   includes zero; E4-2). Never "near chance". One
   sentence says PARDIG still ranks cells better across a storm's whole footprint (in-window AUC
   0.839 against 0.747; 0.341 against 0.143 of the detection ceiling), with the interval from plan
   E5c. The COOLR nearby-problem result is one sentence with the figure in the repo.
6. **Methods note.** The fitted model does not beat LHASA v1's unfitted rule on the same PARDIG
   input at a fixed alert budget (det@2% -0.017 [-0.094, +0.039]); on PR-AUC the model ranks
   somewhat better (+0.083 [-0.032, +0.164] here, interval above zero on 5 of 9 negative sets,
   E4-4). The swap gain does not need the trees: the unfitted rule shows it on its own (E6c).
7. **Lead time: parked (E3-7).** The WeatherNext 2 against ECMWF ENS case study (E9, E9b) stays in
   results.md; the ending carries one sentence with the repo link. The owner decides at Gate B
   whether the section comes back.
8. **What would actually help.** Not a better rainfall product: resolution finer than a 9 km cell,
   a real inventory rather than damage records, and the static layers landslide models are known to
   need and PARDIG cannot supply. The limitation sentence also says no gauge comparison was run and Korea's
   KLES index was not reproduced here (P2-8).

## The framing, and what it may not claim

The intended framing is that an AI-produced precipitation field turned out more useful for
landslide warning than a satellite one. That is defensible on every negative set tested, and it needs
three guards in the text.

- **This is estimate against estimate, not AI against truth.** IMERG is itself an algorithmic
  merged product: passive-microwave retrievals from a satellite constellation, infrared where
  microwave is missing, morphing in between, and for Final a monthly gauge adjustment. Neither
  side of this comparison is observed rainfall. The only independent ground truth in the study is
  the landslide record itself, which is what the models are scored against.
- **No gauge truth.** Every rainfall number in the post is one estimate against another, not an
  error measured against a gauge. Korea has a dense AWS network and this study did not use it;
  saying so is cheaper than being caught by a reader who has. (The 147.5 mm against 20.6 mm
  anecdote is cut, E4-9: no result file backs it.)
- **A wetter product does not win by being wetter.** Half the features are percentiles of each
  cell's own climatology, and a tree model's ranking does not change under a uniform rescaling of
  one product's rain, so a uniform wet bias cannot move the result. Nothing here measures which
  way a non-uniform bias would push it, so the post does not say the gap is understated (E4-5).

## IMERG Early, and PARDIG's training years

LHASA runs on IMERG **Early**, because a warning system cannot wait three and a half months for
Final, so the Early rows are the product a warning system actually runs on. They are not a
real-time test: the PARDIG archive is a retrospective run, and the PARDIG paper trains on GPM CORRA
through December 2023 (2024-2025 held out), so three of the five label years are inside its
training period. CORRA is rain, not landslides. One sentence in the post says so; the temporal
view (train up to 2023, test 2024-2025) is in results.md with its interval (E4-3): on the held-out
years every point difference favours PARDIG, but with 10 event windows (one holds 168 of 305
positives) only PR-AUC's interval excludes zero, +0.288 [+0.025, +0.384]. The post says "favours
PARDIG, too few storms to be sure except on PR-AUC", not more.

## Lines that must survive editing

- **24 windows is the sample size.** Two of them carry 3,548 of the 5,118 records. Every interval
  in this post is wide and the post says so before the reader works it out.
- **The CSI figures that motivated this were measured over Japan against JMA radar.** Nothing here
  validates PARDIG's precipitation skill over Korea, and the post must not imply it does.
- **These are declared-disaster damage records.** A storm that did damage without a declaration is
  in the negative set. Some scored false alarms were real storms. Detection numbers are lower
  bounds.
- **A 9 km cell cannot answer "which hillside".** It never could, and the within-block row is the
  honest measure of that.
- (Parked with the lead-time thread, E4-10: the WeatherNext and TIGGE terms go with the
  forecast case study in results.md and the one ending sentence that links it, not here.)

## Figures

| file | what it carries |
|---|---|
| `docs/figures/swap-detection.png` | the claim: PARDIG minus IMERG Final with intervals (Phase 3: det@1/2/5% and PR-AUC in one figure, E3-9) |
| `docs/figures/negative-set.png` | the gap on every negative set, ERA5-matched as the hard set |
| `docs/figures/within-storm.png` | which storm, not which hillside |

Repo only (README and results.md): `nearby-problem.png` (E3-10), `validation-views.png` and
`detection-by-budget.png` (E3-9), `lead-time.png` (E3-7, parked).

Titles are generated from the result files; a rerun that changes a result changes the title.

## What this is not

Not a warning system, not a hazard map, not a validation of PARDIG over Korea, and not a claim that
machine learning beats a published threshold rule. It is one honest swap test with its sample size
on the label.
