# Notes

## Parked ideas

### Global PARDIG self-supervised pretraining (the original compute plan)

- **Seen so far:** the owner's plan was masked pretraining on the 9 TB global 10-year PARDIG record,
  then fine-tuning on Korea's small label set, with "does pretraining help" as the headline.
- **Why parked:** the measurable effect is far smaller than the measurement noise. Prithvi-EO-2.0
  (600M params, ~58,000 A100 hours) ties a plain U-Net on landslide detection (70.4 mIoU each) and
  wins only at 100 labels; Prithvi-100M gained 0.6 IoU on floods; ClimaX's pretraining gain is
  3-4% RMSE and its own paper reports fine-tuning *hurting* on a 754-sample downstream task;
  PANGAEA finds geospatial foundation models do not consistently beat a supervised U-Net.
  Meanwhile, swapping random for spatial cross-validation moves landslide AUC by 6-18%. Also,
  PARDIG has one variable: slope, lithology, soil and seismicity, which are five of LHASA v2.1's
  six features, cannot be learned from it.
- **Own demo?** Possibly, for a weather audience rather than a hazard one, and only if the question
  became "does pretraining on precipitation fields help precipitation downstream tasks", where the
  label set is large.

### Weakly supervised pretraining on rainfall-threshold pseudo-labels

- **Seen so far:** suggested as a cheaper substitute for self-supervision.
- **Why parked:** a threshold-exceedance label is a deterministic function of the input, so the
  model cannot learn anything the input does not already contain. It is the weakest option
  scientifically and the first thing a reviewer would name.
- **Own demo?** No.

### SatWeave as a direct model input

- **Seen so far:** SatWeave is the other newly opened dataset, 17 bands at 0.1 deg, about 1 h
  latency, and the completed `korea-rain-nowcast` design has measured byte-range cropping for it.
- **Why parked:** landslides are driven by rainfall over hours to days, and PARDIG already ingests
  11 SatWeave channels. Adding raw satellite would add 4.7 TB of reading for a beat the audience
  would not notice.
- **Own demo?** It already has one: the owner's earlier rain-nowcast project.

### 읍면동 boundaries from OpenStreetMap

- **Seen so far:** needed only if the label points turn out to be unusable and labels have to be
  aggregated to administrative units; Korea's own boundary files need an application, OSM's do not
  (ODbL).
- **Why parked:** only the "reduced" or "case study" rungs of the label ladder need it.
- **Own demo?** No.

### Smoothed-DEM ablation

- **Seen so far:** Copernicus GLO-30 is a surface model, so canopy and buildings inflate slope in
  forested hillsides, which is exactly where Korean landslides start.
- **Why parked:** it is an ablation, not a beat. Revisit if forest-edge cells dominate the false
  positives.

### KMA radar or AMeDAS cross-check of PARDIG over Korea

- **Seen so far:** the PARDIG paper validates against JMA Radar-AMeDAS but has no Korea validation;
  KMA's API Hub needs a key.
- **Why parked:** it would strengthen R12 but serves no beat, and the design already avoids
  presenting PARDIG millimetres as observed rainfall.

## Useful references kept out of the brief

- LHASA operational code, including the exact feature engineering:
  `rescaled = rain / regrid(p99, rain)`, `antecedent = concat([yesterday, day_before]).sum("time")`,
  feature order `["Lithology","Slope","pga","gwetprof","antecedent","rain"]`,
  `--slope_threshold` default 10.0 deg, exposure cuts `{"l":0.1,"m":0.5,"h":0.9}`.
- LHASA's public training notebook (the part the repo does not ship):
  `https://git.smce.nasa.gov/eis-freshwater/landslides/-/raw/master/brendan/Landslide-Case-Study.ipynb`
- Korea's official annual landslide record (산사태정보시스템 statistics endpoint
  `/mhms_pub/mhms/notice/getLandslideStats.do`): damage area in ha and deaths by year
  2016-2025 -- 54/94/56/156/**1,343**/27/327/**459**/179/**612** ha, deaths
  0/2/0/3/**9**/0/0/**13**/2/**17**; event counts where published: 2016 157, 2019 1,644,
  2020 6,175, 2021 190, 2022 1,278, 2023 2,410, 2024 1,107, 2025 2,637. 2025's events were 98.5%
  concentrated in 16-20 July. This is the year-stratification the evaluation has to respect.
- KLES regional soil-water-index thresholds in mm, from 산사태정보시스템:
  1-1 105, 1-2 92, 1-3 62, 2-1 62, 2-2 59, 2-3 67, 2-4 113, 3-1 67, 3-2 89, 4-1 130, 4-2 87.
- Other safetydata.go.kr datasets worth knowing: 695 산사태 예보정보 (warnings issued, 20-min
  refresh), 696 산사태 예측정보 (KLES predictions, 5-min refresh), 750 자연재난 사유시설피해정보
  (damage with 피해일자 and 피해시분). data.go.kr 15072172 holds 8,490 rows of past warning
  issue/release records, useful as a verification target for the serving beat.
- The one Korean inventory published with a DOI: Mendeley Data 10.17632/kztfcjyvvh (Yecheon 2023 and
  Gokseong 2020 polygons, CC BY) -- the fallback label set on the case-study rung.
- Reproducible pieces in the owner's earlier rain-nowcast project (read only, do not modify): PARDIG and
  SatWeave latitude run in opposite directions; the live PARDIG reader must handle a missing time
  dimension; both buckets are in US-EAST1.

### NASA's shipped LHASA v2.1 booster as a baseline (cut by review D1-14)

- **Seen so far:** `model.json` is public (300 trees, `binary:logistic`, `base_score 0.1246`), the
  operational `lhasa.py` is public, and the static layers are a 1.56 GB anonymous zip (P8).
- **Why parked:** its six features include `gwetprof` (GEOS-FP / SMAP profile soil wetness), which
  nothing in this design sources and which needs an Earthdata account of its own. Feeding it a NaN
  or our tank index in that slot and calling the result "NASA's model" would misrepresent it. Its
  licence is `NOASSERTION` and unread (R10). The LHASA comparison is `B1`, the v1 rule
  reimplemented, and the README says so.
- **Own demo?** It could carry a separate "run NASA's actual landslide model over Korea" piece once
  an Earthdata account and the licence are settled.

### The global COOLR transfer experiment (cut by review D1-13)

- **Seen so far:** COOLR's global event points are reachable anonymously (R5) and total 32,848 in
  the PARDIG era, which looked like a leave-Korea-out transfer study.
- **Why parked:** the years are 2016: 0, 2021: 24, 2025: 0, and the set is dominated by Brazil and
  the Philippines, so "trained globally" would mean "trained on a few mapped cyclone events". A
  transfer claim off that is not supportable, and it was half of the TPU milestone's cost.
- **Own demo?** Yes, if paired with the other inventories LHASA v2 used (its 95,957 training
  landslides came from 19 inventories, not from COOLR alone).

### The evaluation tail (parked by review D1-10)

Kept out of the shipped core, with citations, in case a reviewer or the owner asks: the full EDuMaP
duration-matrix machinery (Piciullo et al. 2020, doi:10.1007/s10346-020-01486-4, where the same
model scores 14% by a 2x2 table and 43-81% by EDuMaP); the Steger et al. 2021 mixed-effects model
with land cover and reporting domain as random intercepts (doi:10.1007/s10346-021-01693-7); the
Stanley & Kirschbaum 2017 fit-near-roads / validate-everywhere split (NTRS 20170011349); a full
sweep of the aggregation parameters (Calvello & Piciullo 2016 moved POD from 0.00 to 1.00 that way);
leave-watershed-out; 읍면동-day aggregation via OSM boundaries.

### Flow-accumulation TWI (parked by review D1-20)

TWI is one of only two static predictors that rank consistently across Korean studies (with soil
depth), but computing it at 30 m needs flow accumulation across 1-degree tile seams and a library
the probe environment does not have (richdem, pysheds, whitebox). P11 shows the rest of the terrain
stack costs 7.9 s per tile, so this is the only expensive piece. The Laplacian curvature used
instead is seam-free. Worth doing properly in a later round rather than approximately now.

### Three static layers parked by review D1-18

Added during the literature pass from sources nothing had probed, and taken back out the same day:

- **CGLS-LC100 forest type** (needle-leaved vs broad-leaved fractions). Korean studies find forest
  type matters, but WorldCover gives us tree cover without a second source, and a layer nobody has
  opened is not a feature.
- **The USDA soil texture class.** Derivable from the SoilGrids clay, sand and silt we already read,
  but only if the silt layer opens too, which P4 did not test.
- **Slope length, the LS factor.** Needs flow routing, so it is parked with TWI for the same reason.

None of these is expensive; they are parked because this design's rule is that a predictor needs a
probe before it gets a column, and because the static stack is already the part of the model that
reviewers will trust least.

### The demo half, parked by the owner's rescope (2026-12-17)

The owner turned this from a demo into a small research post. These were designed, reviewed and
costed, and they are parked rather than deleted because the design survives if the scope ever
returns:

- **Live serving.** A CPU job on a timer that appends each new 24-frame PARDIG batch to a rolling
  30-day local accumulation store, rebuilds features, runs the exported model and writes a new map.
  P9 is the reason it was specified the way it was: the live frame is one global chunk, a Korea crop
  costs 1.53 s, a 30-day re-read would take 73 minutes against a 60-minute bound, and the folder
  listing alone was 24.6 s and growing by 96 folders a day, so the job had to list only the prefixes
  it needed. That design detail is the useful residue here.
- **The hazard page.** Relative ranking in five classes, the driving rainfall with its age, a
  season-appropriate opening state (P9 measured 0.0 mm/h over Korea in December, so an "empty map"
  opening would have been the common case), the not-an-official-forecast banner above the fold, and
  a 3-second mobile load budget measured rather than asserted.
- **The TPU track.** `M-deep`, a Flax NNX space-time model over the raw rainfall field, reported as
  a label-efficiency curve so a null would be a result. Cut for good reasons that predate the
  rescope and that the brief records: a 600M earth-observation foundation model ties a plain U-Net
  on landslide detection, and the one published study that swapped in a better precipitation product
  called the improvement "modest". A post that answers one question honestly is worth more than a
  demo with a compute story bolted on.

Quota facts kept for the parked TPU track: $1,000 TPU Builders credit, 365 days from
2026-12-10, on the owner's GCP projects (account and project IDs kept off the repo); v5e
quota 512 on-demand and 1536 preemptible in us-east5, us-central1, europe-west4, asia-northeast1,
us-south1 and us-west4, with us-east1 at 0; the TPU helper script lives in another of the owner's repos.

Reusable if it comes back: the live-store probe (`spikes/p9_live_store.py`), the rolling-store
design, the serving failure-mode table, and the safety rules.

### The KLES two-tank index on PARDIG (plan E12, parked by plan review P2-8)

- **Seen so far:** nothing run. Eu et al. 2025 report KLES at about 92.9% hit rate and 84.3% false
  alarm ratio over 2013-2023; the tank parameters are published (Lee et al. 2015).
- **Next experiment:** hourly PARDIG per cell (the feature store is daily only), the two-tank
  equations with regional parameters, the index ratio to the regional threshold as the score, on
  the same 24 windows; det@2%, PR-AUC, within-window AUC.
- **Why parked:** 0.5 of the 1.3 open CPU hours for one repo note; the promise is about swapping
  the rain product, not ranking baselines, and the LHASA v1 rule (E6, E6c) already carries the
  published-rule comparison. The post's ending says Korea's KLES index was not reproduced.
- **Own post?** Possibly, for a Korean landslide reader: "Korea's operational index on an AI rain
  map", if the hourly extraction is done anyway.

### Window edges widened and narrowed by one day (plan E13, parked by plan review P2-11)

- **Seen so far:** nothing run. The windows are the source's 재난구분 declarations, used as given.
- **Next experiment:** rebuild window features with every event window +-1 day and rerun E1 and E2b.
- **Why parked:** the window check that bears on the turn is the length mismatch between 3-day
  negative blocks and 1-12-day event windows (E13b); +-1 day does not test it.
- **Own post?** No.

### Three days ahead: WeatherNext 2 against ECMWF ENS (plan E9, E9b; parked by review E3-7)

- **Seen so far:** on the 6 windows of 2022 both archives cover, the unweighted mean within-window
  AUC is 0.707 for WeatherNext 2 at 3 days against 0.732 for ENS at 1 day; paired interval -0.025
  [-0.177, +0.134], -0.033 without 2022-08-08. Weighted by positives WeatherNext 2 leads (+0.084),
  because 2022-08-08 holds 63% of the positives. Like for like at 3 days (5 windows): +0.039
  [-0.053, +0.134]. All in `docs/results.md` "Three days ahead: one storm" and the lead-time figure.
- **Next experiment:** a forecast archive covering more than one season of label windows (ENS covers
  22; WeatherNext 2's public archive is 2022 only), so the comparison has more than 6 windows.
- **Why parked:** the owner's 2026-12-17 promise covers the swap and the hillside point; H6 is false
  on the agreed metric and the rule made it a single-storm case study. The post keeps one ending
  sentence with the repo link. **Gate B asks the owner** whether the section comes back (it was
  approved as one section at Gate A, before the promise change).
- **Own post?** Possibly, if a multi-season WeatherNext archive opens: "how many days ahead does
  landslide-relevant rain survive".

### In-block AUC with label-position noise removed (parked by draft review D5-2)

- **Seen so far:** records sit at village centres, modelled radius median 1.38 km, p90 2.31 km,
  max 18.97 km (`results/labels/geocode_summary.json`) against a 9 km cell; an edge-crossing
  estimate puts roughly a fifth to a quarter of positives in a neighbouring cell, which is exactly
  an in-block negative. In-block AUC on village-centre labels: PARDIG 0.649, IMERG Final 0.616,
  terrain 0.586 (E5d). The one-day COOLR probe on real positions (10 cells, 2023-07-15, PARDIG
  only) gives same-tile AUC 0.778 (1-day) to 0.854 (peak 1 h), but 0.26-0.54 at 3 and 7 days.
- **Next experiment:** re-score in-block AUC on positives with small `loc_err_km`, or whose
  village centre is at least 2 km from a cell edge; or jitter labels by their `loc_err` and see how
  far the AUC drops. CPU, about 1 hour.
- **Why parked:** Phase 2's two rounds were used up (E3, E4) before the draft review raised it,
  and it would not change the promise: the noise hits every product alike, so the PARDIG-IMERG
  ordering stands. The post now names village-centre labels as a second cause next to resolution.
- **Own post?** No; a repo note in a follow-up, or part of a post that brings a real inventory.
