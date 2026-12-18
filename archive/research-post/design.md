# Design

> **Pre-rescope design, kept as a record.** This is the plan written before Gate A (2026-12-17)
> narrowed the project to one comparison: PARDIG against IMERG and ERA5 at a fixed warning budget.
> Much of it was not built. These components never existed: `labels/fetch_labels.py`,
> `labels/fetch_coolr.py`, `labels/fetch_mendeley.py`, `static/build_cover_soil.py`,
> `static/fetch_hazard.py`, `rain/extract_compare.py` (replaced by `rain/extract_imerg.py` and
> `rain/extract_era5.py`), `model/train_tab.py` (the model is in `eval/run_comparison.py`) and
> `eval/report.py` (`eval/write_results.py` writes the results page). No 시군구-window results
> were produced. The README's Layout section and `docs/results.md` describe what was built.

The hazard unit is a **PARDIG cell-window**: one 0.1 deg cell, one named rainfall event window.
This is set by the labels, not chosen: the Korean inventory dates each landslide to an event window
such as `2023-07-09~07-19 호우`, not to a day (see "Labels" below), so a cell-day unit would require
inventing a date the records do not carry. A positive is a cell with at least one recorded landslide
inside the window; negatives are cells elsewhere in the same window, plus cells in windows drawn from
the rainfall record that produced no landslides. Results are also aggregated to **시군구-window**,
because that is the unit Korea's own system works in and the unit the addresses resolve to most
reliably. P6 is the reason the design never goes finer than this: PARDIG
rainfall ranks the right region in the right storm, but within a 0.5 deg tile it does not rank the
cell that slid above the cell that did not (AUC 0.79 at 1 day, 0.43 at 3 days, 0.26-0.42 at 7 days
against same-tile negatives). Localisation is the static layers' job, and every figure shows a relative
ranking, never a cell-level probability.

Times: PARDIG is UTC, Korea is UTC+9. A KST day D ends at `D 14:45 UTC`, which is the convention in
every probe and in the feature code.

## Grid and data

- **Korea box:** 33.0-38.7N, 125.5-129.7E (0.1 deg: 58 x 43 = 2,494 cells). P3 counted 1,418 land
  cells at 0.1 deg over the wider 33-39N / 124-131E box (this includes Jeju and land north of 38N);
  the modelled set is land cells inside South Korea with mean 30 m slope >= 10 deg, LHASA's own
  masking threshold (`--slope_threshold 10.0` in `lhasa.py`).
- **PARDIG history:** from the rechunked timeseries store, about 120 tiles of 0.5 x 0.5 deg cover
  the box. P2 measured ~2 s and 12.6 MB kept per tile neighbourhood cold; P6 read 22 tiles (550 cells of 0.1 deg over 0.5 deg tiles) in 49 s
  for 771 MB decoded. **The whole Korea 10-year extraction is minutes and about 4 GB decoded, so it
  runs locally or on any CPU; no extraction VM is needed** (this removes the cost item the
  rain-nowcast design needed).
- **PARDIG live (P9, measured):** `gs://pardig_1/NRT/zarr/2026_to_present/<YYYYMMDDTHHMMSS>/predictions.zarr`,
  2-D with a scalar time coordinate (no time dimension), south-up. Folder names are validated against
  `^\d{8}T\d{6}$` before anything is read. 33,619 folders from 2026-01-01, **a complete 15-minute
  series with no gap at all** (min = median = max gap 15 min); the newest frame was 2.25 h old when
  probed, matching the docs' "~2 h at publication". **Each live frame is a single global chunk**
  (shape 1801 x 3600, chunk 1801 x 3600, codecs bytes + zstd), so a Korea crop costs a whole global
  frame: 1.53 s per frame measured from Korea. **This is why the serving job keeps a rolling local
  accumulation store**: re-reading 30 days per run would be 2,880 frames and about 73 minutes, over
  the 60-minute bound the parked serving design had, while appending one 24-frame batch is about
  37 s. Kept here because it is a fact about the store, not about the serving: see `docs/notes.md`.
- **Terrain:** Copernicus DEM GLO-30, 1 deg COG tiles, read at **native 30 m** and aggregated. P3
  shows why: at Yecheon, 120 m slope gives mean 9.2 deg and 1.4% of pixels over 25 deg, while 30 m
  gives 13.0 deg and 10.6%. Per 0.1 deg cell: mean slope, p90 slope, fraction over 15 and 25 deg,
  relief, mean curvature (the Laplacian of elevation) and aspect sin/cos. **Cost, measured (P11):**
  one full 1-degree tile at native 30 m, read plus all derivatives plus aggregation, is 7.9 s at
  713 MB peak RSS, so the whole 32-tile Korea build is about 4.2 minutes on this machine. A
  flow-accumulation **topographic wetness index is parked**: it needs cross-tile seam handling and a
  library the probe environment does not have (richdem, pysheds, whitebox), and TWI is one of only
  two static predictors that rank consistently in Korean studies, so it is worth doing properly
  later rather than approximately now. The Laplacian curvature used instead is seam-free and needs
  no extra library. Known bias: GLO-30 is a **surface** model, so canopy and buildings inflate slope
  in exactly the forested hillsides where Korean landslides start. Stated as a limitation; a
  smoothed-DEM variant is a parked ablation.
- **Land cover:** ESA WorldCover v200 2021, four 3x3 deg tiles, read at 73.7 m (overview 8; P4: 1.3-3
  s per tile, 81 MB decoded for all four). Per cell: tree, crop, built, grass, bare and water
  fractions. Korea's own 임상 (forest type) and 경급 (timber diameter) layers are not available
  without an application, so tree fraction is the open proxy.
- **Soil:** SoilGrids 250 m via the Homolosine VRTs with an on-the-fly warp (P4: 48-57 s per layer
  for a Korea window, 78% valid over the box, the rest sea). Layers verified in P4: bdod 0-5 cm,
  clay 0-5 cm, sand 30-60 cm, soc 0-5 cm. `cfvo` is offered by the service but was not read, so it
  is a nice-to-have rather than a dependency, and the depth set is fixed at M1 rather than assumed. **SoilGrids has no soil depth**, which is one of Korea's official nine factors
  (토심); this is a named gap, not a silent substitution.
- **Seismic and lithology:** GEM Global Active Faults and GLiM, as LHASA v2.1 uses them (PGA and
  lithologic strength). Fetched at M1 by `static/fetch_hazard.py` (R11); if either needs an account, the feature is dropped and the
  drop is reported (risk R11).
- **Labels:** see below.

## Labels, and the gate that decides the whole build

**Primary, and measured rather than hoped for (2026-12-17):** data.go.kr **15125006**, the Korea
Forest Service's `최근 5년간 전국 산사태 발생 이력`, downloaded by the owner as
`산림청_최근 5년간 전국 산사태 발생 이력_20250101.zip`. The main session read the real CSV:

- **5,118 landslide rows, 2021-2025** (2021: 119, 2022: 457, 2023: 798, 2024: 1,107, 2025: 2,637).
- **4,898 rows, 96%, carry a 리-level address** (시도 / 시군구 / 읍면동 / 리).
- The earlier reading that this file has "no date beyond the year" was **too pessimistic**. The
  `재난구분` column carries the **event window**: 24 distinct values, e.g. `2023-07-09~07-19 호우`
  (676 rows), `2024-07-08~07-10 호우` (949), `2025-07-16~07-20` (2,599), `2022-08-08~08-17` (334).
  Typhoon windows are named instead of dated (`제11호 태풍 '힌남노'` 95 rows, `제6호 태풍 '카눈'` 83,
  `제12호 태풍 오마이스` 61) and map to known dates.

By this design's own S1 criteria (>= 500 events, >= 3 years, coordinates or 리-level address) **this
file passes at the full rung**, with multi-day event windows rather than days. That is why the unit
of analysis above is a cell-window: it is the resolution the records actually have, and it happens
to suit a 0.1 deg rainfall product better than a day would. KOGL type 3 (출처표시 + 변경금지), so the
raw file is gitignored and never republished, and only aggregates appear anywhere.

**Now optional:** safetydata.go.kr `DSSP-IF-00134`, which carries `OCRN_YMD` (a real day) and a
`GEOM` point. It would upgrade the unit from window to day and from 리 centroid to a point, so it is
still worth having, but **the project no longer waits on it**. The owner's registration is stalled
anyway (My Page logs them out). If the key arrives, M0 re-runs the acceptance test against it and the
design moves to cell-day; if it never arrives, nothing is lost but resolution.

**Independent secondary:** NASA COOLR via the Earthdata GIS portal (R5, verified by us): 159 mapped
points over Korea for 2023-07-15, plus 21 news-derived reports spanning 2007-2020. Anonymous, no
account, with coordinates and dates. This is figure 2 and the one check on the Korean records that
comes from outside Korea.

**New dependency: geocoding.** A 리-level address is not a coordinate. M0 must map 법정리 names to
centroids, which needs an open 법정리 boundary or centroid source with a licence we can live with
(R24, unprobed). Candidates to try: the 법정동 코드 table with 시군구 centroids as a fallback
resolution, 행정안전부's 법정동 boundary set, OpenStreetMap administrative relations. **The
geocoding error becomes part of the measurement**, not a detail: a 리 centroid can sit a few km from
the actual slope, and at 0.1 deg (about 9 km) that is a meaningful fraction of a cell. The
acceptance test reports the distribution of 리 polygon diameters so the post can state it.

### Label acceptance test (M0, blocking, S1)

`labels/check_labels.py` writes `results/labels/acceptance.json` with: total rows; rows per year;
rows per event window; rows with a 리-level address and rows resolved to a centroid; the distribution
of 리 polygon diameters in km (the geocoding error, R24); rows falling inside the Korea box; the
number of distinct cell-windows and 시군구-windows; the share of positive cells whose mean 30 m slope
is >= 10 deg (a diagnostic, not a pass condition, since these are damage records); and the duplicate
rate within a window. It prints the ladder verdict. **On the file the owner already has, the expected
verdict is "full"**, so this test is now a confirmation with a geocoding check attached rather than a
coin flip.

### Label rescope ladder

| if the test gives | plan | what changes |
|---|---|---|
| >= 500 events, >= 3 years, points or 리 | **full** | cell-window and 시군구-window evaluation, S3 with CIs. **This is the expected rung** |
| 100-499 events, or < 3 years | **reduced** | 시군구-window evaluation only; S3 reported per window rather than with CIs |
| < 100 events, or locations unusable | **case study** | labels fall back to COOLR's 159 points plus the Mendeley inventory (doi 10.17632/kztfcjyvvh, Yecheon 2023 and Gokseong 2020 polygons); the comparison becomes a handful of events described rather than a statistic |
| no usable label source at all | **concept blocker** | stop and ask, with the repro |

### What a window-level evaluation means for the features

A window is 1 to 10 days long. The rainfall features are therefore computed **per cell per window**
as the maximum over the days in the window (the window's worst day, its worst 1 h and 3 h peak, its
worst 3-day accumulation) alongside the window total, each expressed as a percentile of that cell's
own 2016-2025 Jun-Sep distribution of the same statistic. PARDIG covers 2016-2025 while the labels
cover 2021-2025, so the percentile tables are built on the full 10 years even though only 5 carry
labels: more history for the baseline, no leakage, because a percentile of a cell's own climatology
does not use the labels at all.

**Negative windows matter as much as negative cells.** Two kinds: cells elsewhere in a labelled
window (the hard negatives P6 showed we largely cannot separate), and cells in windows selected from
the rainfall record that produced no recorded landslides at all. The second kind is what makes the
comparison a detection problem rather than a localisation problem, and it is where a better rainfall
product should show up if it shows up anywhere. The selection rule for non-event windows is written
down before the metrics are computed and reported in the post, because that choice can move the
numbers more than the rainfall product does.

Nothing in M0 or M1 depends on IMERG. **But M2 itself is not droppable**: the rainfall swap is the
research question, so if the Earthdata login does not arrive, M2 runs against ERA5 from the public
ARCO store instead (R20, verified) rather than being cut.

## Features

Rainfall features are always expressed **relative to the cell's own PARDIG distribution**, which is
also LHASA's convention (daily rain divided by the pixel 99th percentile; ARI against the pixel 95th
percentile). PARDIG millimetres are never presented as observed rainfall.

| feature | definition | why |
|---|---|---|
| `rain_p99` | KST-day accumulation / that cell's p99 of daily accumulation 2016-2025 | LHASA v2.1's top feature (gain 0.74) |
| `ant2` | unweighted 2-day antecedent sum, same normalisation | LHASA v2.1's antecedent feature, for a like-for-like baseline |
| `ari7` | 7-day inverse-square-weighted index, `w_t = (t+1)^-2`, vs the cell's p95 | LHASA v1's trigger, as a baseline and a feature |
| `acc1d_pct`, `acc3d_pct` | percentile of the cell's Jun-Sep distribution | P2: median percentile 99.5 and 99.4 over 15 known events. **P6 separates them sharply**: 1-day still discriminates against same-tile negatives (AUC 0.789 percentile, 0.778 raw) while 3-day does not (0.433 percentile, 0.542 raw, i.e. at or below chance). 3-day is kept because it carries real information against distant negatives (0.882) and because the tank index needs it, not because it localises |
| `peak1h_pct`, `peak3h_pct` | percentile of the cell's Jun-Sep distribution | **`peak1h` is the most robust feature P6 tested** against same-tile negatives (AUC 0.854 percentile, 0.826 raw). `peak3h` was never in P6; its only evidence is P2, where its median percentile over the 15 events is the highest of any window at 99.84. It is kept on that weaker footing and the README says so |
| `acc5d_pct` | 5-day accumulation percentile | the longest window the Korean literature supports (Lee et al. 2014: mean 5-day antecedent 257 mm over 198 events) |
| `swi`, `swi_ratio` | **the actual KLES tank index**, not a "style": the published two-tank model with the per-region parameter set, and its ratio to that region's threshold | reproduces Korea's operational trigger from open global data; a baseline and a feature |
| static terrain | slope mean/p90/f15/f25, relief, Laplacian curvature, aspect sin/cos | localisation, which rainfall cannot do. TWI and soil depth are the only static predictors that rank consistently in Korean studies, and both are parked or proxied here, which is a stated weakness |
| static surface | WorldCover fractions; SoilGrids bdod, clay, sand and soc (the four verified in P4; cfvo is listed by the service but was not read, so it is used only if it opens); **depth to bedrock as a weak 토심 proxy, if the M1 probe finds an anonymous source** (R23) | susceptibility |
| static hazard | PGA, lithologic strength (if open, R11) | LHASA parity |
| calendar | day-of-year sin/cos | season |
| **not features** | distance to road, distance to settlement, population | these rank top in Korean studies but they predict *where reports come from*, not where slopes fail (Steger et al. 2016). They enter only as bias controls in the evaluation (see below), never as model inputs |

Dropped after the literature pass: the 15 and 30-day windows. The 7-day accumulation survives only
as `ari7`, the inverse-square-weighted index, because that is LHASA v1's actual trigger and `B1`
needs it; the plain 7-day sum is gone, and P6 is the reason (same-tile AUC 0.259 percentile,
0.416 raw, i.e. worse than chance, with neighbouring non-slide cells carrying *more* 7-day rain). Kim et al. 2021 (Landslides 18:569-582)
attribute only ~5% of Korean landslides to antecedent rainfall once recession is accounted for; Lee
et al. 2012 found the 3-day sum carried the highest odds ratio; the Chuncheon early-warning system
dropped its 14-day term; and the official KLES tank parameters imply an effective memory of 4 h to
2.9 days (computed from the published a and b coefficients). Our own P6 agrees: 7-day rain was
*worse than chance* against same-tile negatives. Long windows become an experiment, not a default.

### The KLES tank index, in full

Hourly, two tanks, from a rainfall series alone (Lee, Kim, Woo, Kim, Seo, Kwon 2015, 한국방재학회
논문집 15(6):213-221, doi:10.9798/KOSHAM.2015.15.6.213; thresholds from 산사태정보시스템
`/forecast/introForecast.do`):

```
H1(t+1) = H1(t) + r(t+1) - a1*(H1-L1)+ - a2*(H1-L2)+ - b1*H1
H2(t+1) = H2(t) + b1*H1    - a3*(H2-L3)+          - b2*H2
SWI     = (H1 + H2) / H_threshold(region)
```

with the eleven published regional parameter sets (L1, L2, L3, a1, a2, a3, b1, b2) and thresholds
105, 92, 62, 62, 59, 67, 113, 67, 89, 130, 87 mm. The 11 regions are a published
partition of the country by rainfall regime and bedrock class, not a cross-product we can
reconstruct, so `B2` uses the published parameter sets as given and assigns each cell to a region by
the paper's own map. The published parameters were fitted to 176 natural-slope
landslides with known times (1987-2012). Warning levels: 주의보 80%, 예비경보 90%, 경보 100%, and a
special 60% level for severely burned areas.

## Models and baselines

| id | what | role |
|---|---|---|
| `B1` | LHASA v1 rule: `ari7 > cell p95` AND susceptibility class, on PARDIG | published trigger, reimplemented |
| `B2` | the published KLES tank index at 80 / 90 / 100 % of the regional threshold, on PARDIG | Korea's operational trigger, reproduced from open data. KLES's own reported skill for 2013-2023 is HR ~92.9% with FAR ~84.3% (Eu et al. 2025, doi:10.1007/s10346-024-02445-z), which is the number our FAR has to be read against |
| `B2b` | one Korean I-D curve from the literature, on PARDIG: the warning level `I = 34.74 D^-0.56` (Lee et al. 2019, doi:10.9798/KOSHAM.2019.19.5.225) | ground-gauge thresholds applied to a satellite product: the comparison Brunetti et al. 2018 made for Italy and nobody has made for Korea. Reported, not a pass condition |
| `B3` | static susceptibility only (gradient-boosted, no rainfall) | separates "where" from "when" |
| `M-tab` | gradient-boosted trees on the feature table, LHASA-style monotone and interaction constraints | the primary model; CPU, minutes |

**Cut by the design review:** NASA's shipped LHASA v2.1 booster as a baseline. It takes `gwetprof`
(GEOS-FP / SMAP profile soil wetness), which no component in this design sources and which needs an
Earthdata account of its own; feeding it a NaN or the tank index in that slot and calling the result
"NASA's model" would be dishonest, and its licence (`NOASSERTION`) is unread. The LHASA comparison
is `B1`, the v1 rule reimplemented, and the README and page say so. The booster is parked in
`docs/notes.md`.

**Cut by the owner's rescope to a post (2026-12-17):** `M-deep`, the TPU track and the
label-efficiency curve. The evidence against the larger version is in `docs/brief.md` under "What
the research changed" (a 600M earth-observation foundation model ties a plain U-Net on landslide
detection; a better precipitation product gave a "modest" improvement in the one published study
that tried it), and the owner decided a post answering one question beats a demo padded with a
compute story. Parked in `docs/notes.md`. The leave-Korea-out transfer variant on COOLR's global
events was already cut by the design review: the global years are too clustered to carry a transfer
claim (2016: 0, 2021: 24, 2025: 0, dominated by Brazil and the Philippines, R5).

`M-tab` is therefore the only model, and the post's claim is about the rainfall input, not about
the architecture. That is the honest shape of the question anyway: holding the model fixed is what
makes the swap interpretable.

## Evaluation protocol

The design review cut this section down. What follows is the **shipped core**; the parked tail is at
the end of the section with its citations intact, to be pulled back only if a review or the owner
asks. The rule it is trimmed by: a statistic that changes a decision ships, a statistic that only
answers a referee waits.

- **Unit:** cell-window and 시군구-window, set by the labels (see above). 시군구 is the unit Korea's
  legal warnings are issued in and its name comes with every row, so no boundary file is needed for
  that aggregation; the cell-level unit is the one that needs 리 centroids (R24). 읍면동 is parked.
  If the safetydata.go.kr key ever arrives, the same protocol runs at cell-day and the post reports
  both.
- **Negatives: every negative cell-window, with sample weighting. Not undersampling.** This is the one
  place the literature is unambiguous and contradicts the obvious choice: on a 224,378-sample
  Hiroshima dataset with watershed-blocked CV, using all negatives gave the best PR-AUC for every
  algorithm (XGBoost 0.323), weighting matched it while improving calibration error by 0.007-0.012,
  and undersampling and SMOTE both made it worse (RF fell to 0.175) (Tanaka & Goto 2026,
  doi:10.5194/isprs-archives-XLIX-B4-2026-175-2026). The ratio is not a harmless knob: Nocentini et
  al. 2023 showed the learned 2-day rainfall response peak moving from ~2.5 mm at 1:1 to ~30 mm at
  1:10. Probabilities are corrected to the true prior with King & Zeng's Eq. 7 intercept
  correction, which no landslide paper appears to have applied.
- **Headline metrics:** **detection rate at a fixed warning budget** (the fraction of cell-windows or
  시군구-windows we are willing to flag) and **PR-AUC**, with log loss as the proper score. **ROC-AUC is
  reported only in a footnote**: on the Hiroshima data ROC-AUC spanned 0.806-0.859 while PR-AUC
  spanned 0.175-0.323, and Brier sat at 0.038-0.043 regardless, so both are nearly uninformative at
  this base rate. A reliability diagram is published, which appears to be absent from the landslide
  literature entirely.
- **FAR is not computed from the inventory as if it were truth.** Most "false alarms" mean nobody
  reported, not that the model was wrong; LHASA itself substitutes nowcast frequency as an upper
  bound. We report (a) the flagged-fraction as the false-alarm upper bound, and (b) the missed-alert
  fraction `MFB = MA/(MA+FA)`, with `< 0.25` as the published operability bar. Any index that
  includes the no-alert-no-landslide cell is excluded, because it is orders of magnitude larger than
  every other cell and makes any model look good.
- **The multi-day label window gets one sensitivity row**, not a sweep: the window length and the
  minimum interval between landslide events are reported at the chosen value and at one value either
  side. Calvello & Piciullo 2016 moved POD from 0.00 to 1.00 and CSI from 0.06 to 0.82 on fixed data
  by changing aggregation parameters alone, and moving the minimum event interval from 12 h to 24 h
  moved the missed-alert rate from 0.17 to 0.54, so a single unqualified number would be
  meaningless; three are enough to show it.
- **Validation:** four views, always reported together.
  1. leave-region-out **by 시도** (the watershed variant is parked: no basin layer is sourced),
  2. **leave-storm-out**: the effective sample size is the number of independent rainfall events,
     not the number of points. Korea's official counts (2016: 157, 2020: 6,175, 2025: 2,637 of which
     98.5% fell in five days) mean a few dozen independent storms carry everything,
  3. temporal holdout (train <= 2023, test 2024-2025),
  4. random split, shown only to quantify the optimism gap (random CV runs 6-18% optimistic;
     Petschko et al. 2014 saw median AUROC 52.4 spatial versus 79.0 non-spatial in one area).
- **Uncertainty:** paired bootstrap resampling **storms**, not rows.
- **Reporting-bias controls, the cheap half:** road, settlement and population variables are kept
  out of the model entirely (see the feature table), and skill is
  reported **separately by label provenance** (administrative-unit records, coordinate records,
  COOLR mapped events), because LHASA's own table shows the same model scoring 17% on news-derived
  reports and 100% on mapped event inventories. Location error alone can collapse a model: Steger et
  al. 2016 saw AUROC fall 0.85 to 0.69 at 120 m mean error, and slope's permutation importance fall
  from 0.25 to 0.08 while lithology rose, i.e. the importance ranking inverts from position error
  alone. Our labels are reported with "tens to hundreds of metres" uncertainty, so this is measured,
  not assumed away.

**Parked tail** (in `docs/notes.md` with citations): the full EDuMaP duration-matrix machinery
(Piciullo et al. 2020, doi:10.1007/s10346-020-01486-4); the Steger et al. 2021 mixed-effects model
with land cover and reporting domain as random intercepts; the Stanley & Kirschbaum 2017
fit-near-roads / validate-everywhere split; a full sweep of the aggregation parameters; the
leave-watershed-out variant; 읍면동-day aggregation. Kept in the core because they are each a few
lines and they change what we would conclude: the all-negatives weighting, King & Zeng's intercept
correction, the reliability diagram, leave-storm-out, and the per-provenance breakdown.

## Components

| component | job | serves (beat / criterion) | platform feature used |
|---|---|---|---|
| `labels/load_kfs_csv.py` | **the primary label path now**: read the owner's 15125006 CSV, normalise the 24 `재난구분` values into (start, end) windows (dated windows parsed, typhoon names mapped through a small table in the repo with its sources), keep 시도/시군구/읍면동/리, write a local parquet under `labels/raw/` (gitignored, never redistributed, KOGL-3) | S1, figure 1 | - |
| `labels/geocode_ri.py` | 리 name plus 시군구 to a centroid, from whichever open 법정리 source R24 settles on; records the source and licence per row, and the 리 polygon diameter so the geocoding error is reported rather than hidden; falls back to the 읍면동 or 시군구 centroid with the coarser resolution recorded | S1, S7 | - |
| `labels/fetch_labels.py` | **optional upgrade path only**: pull `DSSP-IF-00134` with the key from `$SAFETYDATA_KEY` if it ever arrives, for day-resolution dates and real points, page through, reproject EPSG:3857 -> 4326, write a local parquet under `labels/raw/` (gitignored, never redistributed, KOGL-3). **Every URL, exception and response body passes through one `redact()` helper that strips `serviceKey=...` before anything is printed, raised or written**; no response body from this API is ever written under `results/` | S1, S7 | - || `labels/check_labels.py` | the acceptance test above; writes `results/labels/acceptance.json` and prints the ladder verdict | S1 | - |
| `labels/fetch_coolr.py` | COOLR events, reports and polygons for Korea and globally, from the Earthdata GIS portal, anonymously | beat 3, S2 | - |
| `static/build_terrain.py` | Copernicus DEM tiles at native 30 m -> slope stats, Laplacian curvature, aspect, relief -> 0.1 deg aggregates (measured: 7.9 s and 713 MB peak per tile, ~4.2 min for Korea, P11) | beats 1, 4, 5; S7 | - |
| `static/build_cover_soil.py` | WorldCover fractions and SoilGrids layers -> 0.1 deg | beats 1, 5; S7 | - |
| `static/fetch_hazard.py` | the M1 probe for the three layers nothing has sourced yet: GEM Global Active Faults and GLiM for PGA and lithologic strength (R11), and an anonymous depth-to-bedrock source for the 토심 proxy (R23). Each layer is independently droppable and the README records which ones made it | S2, susceptibility | - |
| `labels/fetch_mendeley.py` | only on the ladder's case-study rung: the Mendeley polygon inventory (doi 10.17632/kztfcjyvvh, Yecheon 2023 and Gokseong 2020), as a fallback label source | S1 (case-study rung) | - |
| `run_all.sh` | **the one documented command S7 promises**: it runs every predictor build from a clean checkout in dependency order (terrain, cover and soil, hazard layers, PARDIG features), skipping the label and comparator steps that need credentials, and prints a manifest of every output with its source URL and licence. This is what a reader runs to reproduce the predictors with no account at all | S7 | - |
| `rain/extract_pardig.py` | the Korea tile stack from the rechunked store; daily accumulations, peaks, percentile tables and the KLES tank index, 2016-2025 | all beats, S2, S3 | PARDIG rechunked timeseries store |
| `rain/extract_compare.py` | the same features from three comparators: **IMERG Final** (`GPM_3IMERGHH.07`) and **Early** (`GPM_3IMERGHHE.07`) over OPeNDAP, one cell per request so no global file is ever fetched, and **ERA5** `total_precipitation` from the public ARCO store (anonymous, P10). Authentication is the owner's existing `~/.netrc` (mode 600): the code **never reads, copies, logs or prints it**, it passes `--netrc` plus a cookie jar in the scratch directory and lets curl do the rest. Bulk pulls run on the GCP VM, not on this machine | beat 2, S3 | - |
| `model/train_tab.py` | `M-tab` plus `B1`, `B2`, `B2b`, `B3`; writes fold-wise metrics as JSON | S2, S4 | - |
| `figures/make_figures.py` | the post's four figures with plotkit, light and dark: the swap with its CIs, the Yecheon map with COOLR's points, the P6 same-tile separation, and the open-data table | the post | - |
| `eval/report.py` | detection at a fixed warning budget, PR-AUC, log loss, reliability diagram, MFB, the four validation views side by side, bootstrap over storms, the per-provenance breakdown, the figures for beats 2 and 4 | S2, S3, S4 | - |
| `scripts/check_secrets.sh` | greps the worktree and the git history for credential shapes and for the value of `$SAFETYDATA_KEY`, asserts `labels/raw`, `results/labels`, `.env`, `.netrc` and any cookie jar are untracked, writes `results/secret_scan.json`, exits non-zero on a hit. Runs as the last step of every build round | S7 | - |

## Safety (a first-class concern)

Rescoped 2026-12-17: there is no live map and no page any more, so most of the original surface is
gone. What remains still matters, because a post with a Korea hazard figure in it can be screenshotted
and passed around without its caption, and Korea already has an official system.

1. **Relative, not absolute.** The headline layer is "today's model score for this cell, as a
   percentile of that cell's own 2016-2025 score distribution", shown in five ranked classes. The
   calibrated probability exists in the data and in the methods panel, but it is not the headline,
   because P6 shows the inputs do not support a cell-level probability and because an absolute
   number invites exactly the misreading the disclaimer warns against.
2. **Every map figure is a past date, never "today"**, and says so in the image itself, not only in
   the caption, so a screenshot cannot be mistaken for a live warning. The post states in its own
   first paragraph that this is research, not a forecast, and points at 산림청's 산사태 예보 and
   기상청's warnings.
3. **No advice.** No evacuation guidance, no "safe/unsafe", no addresses, no routing.
4. **The honest-weakness figure is in the post, not in a footnote** (figure 3), and every number in
   the post is a leave-region-out number.

## Secrets and data flow

- `$SAFETYDATA_KEY` (label API) is read from the environment; the Earthdata credentials are never
  read by us at all (see below). They never enter chat, logs, the repo, model context, a figure or the post.
  `.gitignore` covers `.env*`, `.netrc`, `*.key`, `credentials*.json` from the first commit, and
  **`results/labels/` as well**.
- **The label key travels in the query string**, which is the one real leak path here: an
  unauthenticated call to `https://www.safetydata.go.kr/V2/api/DSSP-IF-00134` returns
  `{"resultCode":"30","errorMsg":"등록되지 않은 서비스키"}` (P7), so the key is a `serviceKey=`
  parameter. Any HTTP exception string therefore carries it, and this repo's own probe convention
  writes exception text into `results/probe/*.json`, which is tracked. Three rules follow:
  one `redact()` helper strips `serviceKey=[^&]*` from every string the label client prints,
  raises or writes; nothing the label API returns is written under `results/`;
  `check_labels.py` asserts the key does not appear in `acceptance.json` before writing it.
  `scripts/check_secrets.sh` enforces all of this against the worktree and the git history.
- **The Earthdata credentials live in the owner's own `~/.netrc` (mode 600) and we never touch the
  file.** We do not read it, copy it, write one of our own, or put a password on a command line; the
  client gets `--netrc` and a cookie jar under the scratch directory, and the cookie jar counts as a
  credential too (0600, scratch only, never committed). This replaces the earlier plan to write a
  temporary `.netrc`: not writing one at all is a better answer than writing one carefully.
  `$EARTHDATA_USER` and `$EARTHDATA_PASS` are no longer used by anything.
- GCP: the owner's local `gcloud` ADC stays on this machine; any cloud work runs as a dedicated
  service account whose key is never downloaded.
- **Label data never leaves the machine or the private repo.** KOGL type 3 forbids distributing a
  modified version, so `labels/raw/` is gitignored, no figure publishes a point location or a 리 name, and the
  repo holds only aggregate counts and model outputs. COOLR points (CC-compatible, NASA public) are
  what figure 2 draws.
- Data: public buckets and OPeNDAP -> this machine (plus one CPU VM for the comparator pull) -> a
  feature table of a few hundred MB -> model -> metrics JSON -> figures -> the post. Nothing is
  served, nothing is scheduled, and no cloud storage or service account exists.

## Trust boundaries

Smaller than before: nothing is served, so nothing takes a request from anyone.

- **Public Zarr and COG data** enters `extract_pardig.py`. It is only numbers; the risks are
  malformed or missing data. Stops: `zarr.json` is parsed as JSON and its codec list checked before
  any chunk is read; shape, dtype and coordinate-orientation checks (PARDIG is south-up, every other
  source is north-up: a unit test pins this); a NaN-fraction threshold. On failure the extraction
  fails closed rather than writing a silently wrong feature table.
- **The label API response** is third-party text (`ADDR`, `DST_NM`). It is parsed as JSON, never
  evaluated, never interpolated into a shell command or SQL, and only coordinates, dates and codes
  reach the model. Free-text fields never reach a figure.
- **COOLR GeoJSON** likewise: `event_title`, `location_description` and `source_link` are
  third-party strings, used for provenance counts only, never rendered as text or links.
- **The OPeNDAP responses** are ASCII; they are parsed with a strict numeric reader, and a response
  that does not match the requested index range is discarded rather than coerced.

## Failure modes

All the live-serving rows are gone with the serving. What is left is about the post being wrong or
unpublishable rather than about a map going stale.

| failure | what it means | handling |
|---|---|---|
| the labels turn out thinner than the CSV suggests | the question cannot be answered at cell resolution | the rescope ladder decides at M0, before any model work |
| label API key not issued yet | no Korean labels at all | M0 runs on COOLR only, the ladder verdict is deferred, and M1 (static layers and PARDIG features) proceeds, because none of it depends on the labels |
| the 15125006 CSV turns out to have no usable date or location | one of two hoped-for sources is gone | expected, not feared: P7 already showed the API form has neither. The post's label section says what each source does and does not carry |
| the comparison comes out null | the headline claim evaporates | **this is a publishable outcome and the post is written for it**: the figure is the overlapping intervals, and the P6 figure explains why a 0.1 deg product may not be able to tell the difference. The post is not rewritten to find a winner |
| a cell's percentile table is missing (new cell, bad tile) | a hole in a figure | masked and counted, drawn as grey, never as low hazard; the count appears in the caption |
| the comparator arms are not actually comparable (different periods, different percentile bases) | a wrong headline | the single largest methodological risk in the rescoped project: every arm is scored by `eval/run_comparison.py` on the same rows, the same shared features and the same folds, so only the rainfall product changes (the as-built check; the planned `eval/report.py` assertion was never written) |
| Copernicus DEM canopy bias inflates slope | over-ranked forest edges | stated limitation in the post; a smoothed-DEM ablation is parked |
| cost overrun | none | the cap is USD 30 and the only billable item is one CPU VM; alert at 50% and 90%, spend journaled each round |

## Milestones

Rescoped 2026-12-17. Four milestones, no serving, no TPU.

| id | milestone | figures / criteria | status |
|---|---|---|---|
| M0 | **label gate**: fetch the labels (or COOLR only), check the 15125006 CSV, run the acceptance test, pick the ladder rung. Then a walking skeleton: the static stack for a few tiles, PARDIG features for label days plus controls, a first `M-tab`, one crude figure | S1 | open |
| M1 | the full Korea static stack at 30 m (~4.2 min, P11) and the 2016-2025 PARDIG feature table; `B1`, `B2`, `B2b`, `B3`; the R11 and R23 probes (PGA, lithology, depth to bedrock); S7's `run_all.sh` | figure 4; S2, S7 | open |
| M2 | **the question**: the evaluation core (four validation views, detection at a fixed warning budget, PR-AUC, log loss, reliability diagram, bootstrap over storms), then the rainfall swap across PARDIG, IMERG Final, IMERG Early and ERA5, with CIs | figure 1; S2, S3, S4 | open |
| M3 | the four figures with plotkit, the post draft, the README that makes every number traceable, and the DeepMind feedback draft | all figures | open |
| M4 | parked with the demo scope: live serving, the hourly timer, the hazard page, the TPU track, SatWeave as a direct input, flow-accumulation TWI, CGLS-LC100 forest type, USDA texture class, slope length, smoothed-DEM ablation, KMA radar cross-check, 읍면동 labels from OSM, NASA's LHASA booster as a baseline, the global COOLR transfer experiment | - | parked |

## Budget

| item | estimate | note |
|---|---|---|
| everything on this machine: extraction, terrain build, feature tables, `M-tab`, baselines, figures | **$0** | measured, not assumed (P2, P6, P9, P11) |
| one CPU VM for the IMERG and ERA5 pulls | $10-25 | IMERG over OPeNDAP is one request per cell per half hour, so a 10-year Korea history is request-bound rather than byte-bound, and ERA5's ARCO store is global-per-hour chunked (P10). Both belong in-region, not on a 7 GB WSL host |
| **cap** | **$30** | owner's decision at Gate A. **No TPU**: the USD 60 sub-cap and the USD 180 cap are withdrawn |

Calendar: about a week of agent time (M0 1-2 days once the key exists, M1 2 days, M2 2-3 days,
M3 2 days).

## Safe checks

Reviewers may run these. All read public data anonymously and cost nothing.

- `.venv/bin/python spikes/p1_access.py /tmp/p1.json` (PARDIG metadata plus one cell's 10-year series)
- `.venv/bin/python spikes/p5_coolr.py /tmp/p5.json` (COOLR counts and the Korea points; JSON only)
- `.venv/bin/python spikes/p3_terrain.py /tmp/p3.json` (~110 MB of DEM overviews, ~45 s)
- `.venv/bin/python spikes/p4_cover_soil.py /tmp/p4.json` (~80 MB, ~4 min, mostly SoilGrids warping)
- `.venv/bin/python spikes/p2_antecedent.py /tmp/p2.json` (~190 MB, ~30 s)
- `.venv/bin/python spikes/p7_label_api.py /tmp/p7.json` (four unauthenticated API calls, JSON only)
- `.venv/bin/python spikes/p8_baseline_assets.py /tmp/p8.json` (four HEAD requests, no downloads)
- `.venv/bin/python spikes/p9_live_store.py /tmp/p9.json` (one folder listing plus one live global
  frame, ~30 s)
- `.venv/bin/python spikes/p10_era5_fallback.py /tmp/p10.json` (two ARCO store metadata reads plus
  one cell-day, ~20 s; a cell-day here is the probe's own unit, not the design's)
- `.venv/bin/python spikes/p11_terrain_30m_cost.py /tmp/p11.json` (one full 30 m DEM tile, ~8 s,
  ~700 MB RSS)
- `bash scripts/check_secrets.sh` (greps only; writes `results/secret_scan.json`)
- `.venv/bin/python spikes/p6_discrimination.py /tmp/p6.json` (~770 MB decoded, ~50 s) -- the
  heaviest; do not run it in a loop.

Do not run anything that needs `$SAFETYDATA_KEY` or the owner's Earthdata `~/.netrc`, and no `gcloud` command that
creates anything.
