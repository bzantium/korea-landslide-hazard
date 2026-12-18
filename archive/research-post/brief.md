# Brief

This file began as a research-demo brief and was rescoped to a research post at Gate A on
2026-12-17. The fields directly below are the research-post brief (Phase 1, written 2026-12-17 after
the experiments had already run); everything under "Background" is the original brief, kept because
the plan, the ledger and the design cite it. Where the two disagree, the fields below win.

- **Topic:** does swapping the rainfall product under a fixed landslide model (DeepMind's PARDIG
  for NASA's IMERG, which LHASA runs on, or ERA5) find more real Korean landslides, and at what
  scale?
- **Environment:** this machine only (WSL2, 12 cores, 7.9 GB RAM, no accelerator; P13). Anonymous
  GCS Zarr for PARDIG, ERA5 and the WeatherBench2 forecast archives; IMERG over OPeNDAP with the
  owner's Earthdata login in `~/.netrc` (never read by our code); the data.go.kr 15125006 label CSV
  the owner downloaded (KOGL type 3, gitignored). Cap USD 30, no TPU; spend so far USD 0.
- **Reader:** ML and Google-ecosystem developers (TPU Builders, GDE lists, this blog's readers) who
  know what a precipitation product and a classifier are but not landslide hazard; a smaller second
  reader who works on landslides and will ask about labels, negatives and scale first.
- **Promise:** (changed by the owner, 2026-12-17, after E1b's pre-registered rule fired) swapping
  IMERG for PARDIG, with the same model and features, raises Korean landslide detection on every
  negative set and metric tested (the one easy-set 2% budget result is within noise); inside a
  storm, no product finds which hillside fails. Superseded promise, kept for the record: "a better
  rain map does find more landslides, but only once the question is hard".
- **Main question:** if the landslide model is held fixed and only the rainfall input is swapped,
  does detection of real landslides move, and on which question does it move?
- **Prior work:**
  - PARDIG paper, Shalev et al. 2026, https://arxiv.org/abs/2611.13941: better precipitation skill
    than IMERG Final over Japan against JMA radar (CSI 0.51 vs 0.37 at 1 mm/h). Not Korea, not
    landslides.
  - LHASA v1, Kirschbaum and Stanley 2018, https://doi.org/10.1002/2017EF000715: the antecedent
    rainfall percentile rule this post uses as its unfitted baseline.
  - LHASA v2, Stanley et al. 2021, https://doi.org/10.3389/feart.2021.640043: the XGBoost nowcast
    on IMERG; per-inventory hit rates vary from 0% to 93%.
  - Stanley et al. 2025, https://doi.org/10.1175/JAMC-D-25-0021.1: retraining LHASA on IMERG V7
    instead of V6 gave "statistically significant" but "modest" gains. The closest published
    answer to this question, for a smaller change of rain product.
  - Eu et al. 2025, https://doi.org/10.1007/s10346-024-02445-z: Korea's operational KLES, hit rate
    about 92.9% with false alarm ratio about 84.3% over 2013-2023.
  - Brunetti et al. 2018, https://doi.org/10.1016/j.rse.2018.03.016: gauge against satellite
    rainfall thresholds for Italian landslides; nobody has done the product swap for Korea.
- **What this post adds:** the first landslide test built on PARDIG, run as a controlled swap on
  one Korean inventory with the window as the unit of evidence, and the finding that the swap
  helps on every negative set tested, easy or rain-matched, while no product finds which cell in a
  half-degree block fails (PARDIG still ranks cells better across a storm's whole footprint, E3-4).
  The one-storm forecast backtest (WeatherNext 2 against ECMWF ENS) is parked to the repo (E3-7;
  the owner decides at Gate B).
- **Probe results:** (files in `results/probe/`)
  - P1/P2 `p1_access.json`, `p2_antecedent.json`: the rechunked PARDIG store returns 10 years for a
    0.5 deg tile in one chunk (0.05 s warm, about 2 s cold). Changed: Korea extraction runs on this
    machine, no extraction VM.
  - P3 `p3_terrain.json`, P11 `p11_terrain_30m_cost.json`: 120 m slope badly understates 30 m
    slope; the 30 m stack costs 7.9 s and 713 MB per tile. Changed: terrain at native 30 m.
  - P4 `p4_cells_tree.json`, `p4_cover_soil.json`: WorldCover and SoilGrids readable anonymously.
  - P5 `p5_coolr.json`: NASA COOLR has 159 mapped Korean points for 2023-07-15, the only
    coordinate-level labels. Changed: an independent event for the localisation figure.
  - P6 `p6_discrimination.json`: on that event PARDIG separates landslide cells from distant cells
    (AUC 0.92-0.95) but not from neighbours in the same tile (0.79 at 1 day, below 0.55 at 3 and
    7 days). Changed: the evaluation ranks inside storms and blocks as well as across them.
  - P7 `p7_label_api.json`: the safetydata.go.kr label API needs a key; superseded by the
    15125006 CSV (5,118 rows, 24 event windows), which changed the unit to the cell-window.
  - P8 `p8_baseline_assets.json`: LHASA's shipped booster needs soil wetness we do not source.
    Changed: the LHASA baseline is the v1 rule, reimplemented, not the v2 booster.
  - P9 `p9_live_store.json`: the live store is one global chunk per frame; moot after the rescope.
  - P10 `p10_era5_fallback.json`: ERA5 precipitation is anonymous. Changed: a no-account arm.
  - P12 `p12_forecast_stores.json`: WeatherNext 2 (2022, 64 members) and ECMWF ENS (2016-2024)
    archives open anonymously with 24 h precipitation. Changed: the lead-time section is feasible
    at USD 0.
  - P13 `p13_env.json`: 12 cores, 7.9 GB, no accelerator. Every remaining run fits.
- **Narrative style:** (owner, 2026-12-17: lead with the result; the 2% null becomes a short methods
  note, so the spine below is superseded by claim and evidence) investigation (spine), because the material is a surprise and its cause: the
  obvious experiment came back null, the obvious explanation (the products are equivalent for this
  job) was ruled out by changing the negatives, and the cause turned out to be what the model was
  being asked. One section borrows the comparison style (WeatherNext 2 against ECMWF ENS on the
  same storms). Not a benchmark report: the numbers are evidence for the turn, not the product.
- **Hypotheses:** (results so far in brackets; all at a 2% warning budget unless named,
  window-held-out view; every difference is the full-sample point difference with the 95% paired
  bootstrap interval over the 24 event windows (E3-2); run tag in `docs/results.md`)
  - H1: PARDIG detects more landslide cell-windows than IMERG Final with every non-event block as a
    negative (false if the interval on the difference includes zero). [+0.066, [-0.012, +0.239]:
    not shown at 2%. E1b (cpu-20261217): PR-AUC +0.224 [+0.035, +0.294], det@1% +0.161
    [+0.008, +0.458], det@5% +0.046 [+0.002, +0.119] exclude zero; det@2% +0.066 [-0.012, +0.239]
    does not. **H1 holds on every metric but det@2%**; the owner changed the promise (2026-12-17).
    After the D5 geocoder fix (cpu-20261217h, 760 positive cell-windows): det@1% +0.184
    [+0.024, +0.506], det@2% +0.062 [-0.020, +0.231], det@5% +0.042 [+0.001, +0.119], PR-AUC
    +0.205 [+0.052, +0.274]: same reading]
  - H2: the same holds with only rain-matched negatives, blocks as wet as a real event, **the
    negatives chosen on ERA5's rainfall, a product neither arm is** (false if that interval
    includes zero). [E2b: ERA5-matched +0.135 [+0.053, +0.344]: **holds**. Matched on IMERG
    Final +0.353, on both +0.377, on PARDIG (the superseded E2 set) +0.277, all excluding zero.
    E13b, event-length negatives: +0.245 [+0.063, +0.502] ERA5-matched. cpu-20261217h: +0.126
    [+0.044, +0.350]: holds]
  - H3: against IMERG Early, the product an operational system can use, PARDIG detects more on
    both negative sets (false if either interval includes zero). [After the E4-1 feature fix
    (cpu-20261217f): +0.168 [+0.030, +0.264] on all negatives, +0.239 [+0.094, +0.394]
    ERA5-matched: **holds**. (Before the fix, with Early's 3-day sum missing everywhere: +0.146,
    +0.260.) cpu-20261217h: +0.176 [+0.026, +0.275], +0.200 [+0.082, +0.346]: holds. Not a real-time test: the PARDIG
    archive is retrospective and PARDIG trains on GPM CORRA through 2023 (E3-5)]
  - H4: inside a labelled storm, no product ranks the landslide cells much above chance (false if
    any product's within-block AUC exceeds 0.75). [Unweighted mean over window-blocks (primary,
    E3-4): PARDIG 0.649, IMERG Final 0.616 (weighted 0.686, 0.633): **holds** against 0.75, but
    not as "near chance": every in-block AUC is above 0.5 (PARDIG [0.609, 0.684]) and terrain alone
    reaches 0.586; PARDIG adds +0.063 [+0.032, +0.091] to terrain inside a block, IMERG Final
    +0.029 [-0.011, +0.066] (E4-2). Across a whole window PARDIG ranks better, 0.839 against 0.747,
    0.341 against 0.143 of the detection ceiling (E5b), +0.092 [+0.044, +0.146] (E5c).
    cpu-20261217h: in block PARDIG 0.649, IMERG Final 0.624, terrain 0.588, PARDIG minus IMERG
    Final +0.024 [-0.005, +0.059], **a tie in the block** (it was +0.033 [+0.005, +0.066] on the
    hash-order labels); across a window 0.840 against 0.748, +0.092 [+0.039, +0.148]]
  - H5: the fitted model beats LHASA v1's unfitted percentile rule on the same PARDIG input (false
    if the rule matches or beats it). [rule 0.796, model 0.779; E6b model minus rule det@2% -0.017
    [-0.094, +0.039]: **refuted** at a fixed budget, the tie is within noise; on PR-AUC the model is
    ahead on every row and the interval excludes zero on 5 of 9 negative sets (E4-4)]
  - H6: WeatherNext 2 three days ahead ranks cells inside storms at least as well as ECMWF ENS one
    day ahead (false if its within-window AUC, **the unweighted mean over windows**, fixed at P2, is
    lower). [Unweighted 0.707 against 0.732: **false**. The positive-weighted 0.830 against 0.746
    is mostly one storm, 2022-08-08 over central Korea (82 of 133 positives). E9b: -0.025
    [-0.177, +0.134], without that storm -0.033: single-storm case study, parked to the repo (E3-7)]
  - H7: PARDIG detects more than ERA5, the no-account arm (false if the interval includes zero).
    [+0.339 [+0.067, +0.582] at det@2%, PR-AUC +0.233 [+0.086, +0.348] (`era5_all.json` in the run
    tag of `docs/results.md`; +0.320 quoted earlier was the bootstrap mean, E3-2, and +0.413 a stale
    file, P2-7). Holds; repo only]
- **Structure:**

  | part | section | job | words |
  |---|---|---|---:|
  | motive | Why I asked | DeepMind opened PARDIG; LHASA runs on IMERG; I wanted to see whether a better rain map finds more landslides, with only open data and this machine | 250 |
  | setup | 5,118 records, 24 storms | the labels are damage records grouped into 24 declared windows, so n is 24; the fixed model and the swap in one paragraph | 400 |
  | claim | The swap helps | PARDIG minus IMERG Final on all negatives, every metric with its interval; the 2% budget null as a two-sentence note on how one budget nearly hid it (swap figure) | 400 |
  | evidence | On every negative set | ERA5-matched negatives (named in one sentence) and the Early arm with the training-years sentence (E3-5); one combined sentence with a repo link for event-length negatives (E13b) and the unfitted v1 rule on each product (E6c); other matched rows in results.md only (E3-8) (negative-set figure) | 350 |
  | evidence elsewhere | Which storm, not which hillside | within-block AUC (unweighted) weak for both, 0.649 against 0.624 with terrain alone at 0.588 as the reference (E4-2), the difference within noise, +0.024 [-0.005, +0.059] (E5c, cpu-20261217h); one sentence that PARDIG ranks cells better across a storm's footprint, +0.092 [+0.039, +0.148] (E3-4, E5c); village-centre labels named as a second cause (D5-2); the COOLR nearby problem as one sentence, figure in the repo (E3-10) (within-storm figure) | 450 |
  | ending | What would actually help | finer resolution, a real inventory, static layers; limitations (no gauge comparison; Korea's KLES index not reproduced; PARDIG's training years); how it was measured (one paragraph: the model-vs-rule tie, the views and the budgets, repo link); one sentence on the parked forecast case study with the repo link; PARDIG disclaimer | 400 |

- **One post or a series:** one post. The lead-time result was one section at Gate A; after the
  promise change it supports no claim, so it is parked to the repo with one ending sentence (E3-7).
  Gate B asks the owner whether it comes back.
- **Title candidates:**
  0. "A Better Rain Map Finds More Landslides, Not Which Hillside" (recommended after the promise
     change, 2026-12-17; finding). Candidate 1 below no longer fits the result
  1. "A Better Rain Map Found More Landslides, Once the Question Got Hard" (superseded)
  2. "Does a Better Rain Map Find More Landslides?" (question)
  3. "Which Storm, Not Which Hillside" (claim), subtitle "Swapping DeepMind's PARDIG for NASA's
     IMERG under one landslide model, on 24 Korean storms"
  4. "The Rain Map Mattered Only When the Storms Were Matched" (claim)
- **Cover idea:** (the relation changes with the promise to "the better map finds the storm, not the
  hillside"; picture 1 needs rework at Phase 3) the old relation was "the difference shows only among look-alike storms". Three
  pictures to draw, no words or numbers on the cover: (1) a row of near-identical storm clouds over
  a mountain ridge, with a lens picking out the one whose slope below carries a fresh slide scar;
  (2) two rain clouds of different texture pouring through the same single sieve onto one hillside,
  the sieve standing for the fixed model; (3) contour lines of a hillside under a coarse square
  grid, with the slide scar smaller than one square. Palette from terrain and wet rock (slate,
  moss, clay), and different from the covers of the two previous posts (`img/posts/20261206`,
  `img/posts/20261209`); no cream background, no serif.
- **Out of scope:** a warning system or hazard map; any claim that PARDIG's rainfall is validated
  over Korea (no gauge comparison was run); cell-level or hillside-level prediction; real-time use
  (WeatherNext's real-time terms restrict Korea); machine learning against threshold rules as a
  general claim; the parked demo material in `docs/notes.md`.
- **Companion repo:** `korea-landslide-hazard` (kept at Gate A; private on GitHub when pushed).
- **Published:** not yet; **Announced:** not yet
- **Going public:** not yet

## Background (the original brief, kept as written)

- **Idea:** Rainfall-triggered landslide hazard for South Korea built on Google DeepMind's newly
  opened PARDIG precipitation dataset, written up as a small research post, measured
  on CPU to a static page, and evaluated against real landslide records. Owner chose it on
  2026-12-17 (Gate 0 done in the owner's session; no candidates here).
- **The research question:** PARDIG beats NASA's IMERG on precipitation skill (CSI 0.51 vs 0.37 at
  1 mm/h against JMA radar; 0.38 vs 0.29 at 4 mm/h, both over Japan). NASA's LHASA landslide nowcasting system runs
  on IMERG. **Does swapping the rainfall product through to a landslide model actually improve
  detection of real landslides, and at what spatial scale?** Nobody has published anything built on
  PARDIG yet.

## Platform and access

- **PARDIG-NRT** (primary rainfall input), anonymous, no account:
  - archive maps `gs://pardig_1/NRT/zarr/2016_to_2025/predictions.zarr`, chunks (4, 1801, 3600)
  - **timeseries copy** `gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr`,
    chunks (time: -1, 5, 5): the whole 10-year 15-min series for a 0.5x0.5 deg tile in one chunk
  - live `gs://pardig_1/NRT/zarr/2026_to_present/<YYYYMMDDTHHMMSS>/predictions.zarr`, 2-D, scalar
    time coordinate
  - dims time=350,657 (2016-01-01T07:45 to 2025-12-31T23:45), latitude 1801 (**-90 to 90**,
    opposite to SatWeave), longitude 3600 (0 to 359.9). `precipitation` float32 in m/h, x1000 =
    mm/h. **Deterministic rates cap at 75 mm/h** (docs, verbatim: "the upper calibration threshold
    of the model, which can clip localized peak convective intensities").
  - publication: batches every 6 h after each ECMWF HRES cycle (00/06/12/18 UTC), 24 frames at a
    time; newest frame ~2 h old at publication, oldest ~7.5-8 h, ~5 h on average (docs). This repo's own
    P9 measured the newest frame at 2.25 h and found no gap at all in 33,619 frames; the mean arrival
    delay is cited from the docs, not measured here.
  - **PARDIG is itself a model output:** trained only on GPM CORRA (spaceborne radar); NRT inputs
    are ECMWF HRES upper air plus SatWeave 11 channels, no gauges and no ground radar anywhere in
    inputs or targets. This is stated plainly in the post.
  - licence CC BY 4.0; cite Shalev et al. 2026, arXiv:2611.13941.
- **Labels** (see "Labels" below): `행정안전부_산사태_발생이력`, safetydata.go.kr dataSn=125, API
  `DSSP-IF-00134`, free key, KOGL type 3. Secondary and independent: NASA COOLR via
  `https://gis.earthdata.nasa.gov/portal/rest/services/Landslides/` (anonymous, verified).
- **Static predictors**, all anonymous, no account (verified, R3-R4):
  Copernicus DEM GLO-30 `https://copernicus-dem-30m.s3.amazonaws.com/`;
  ESA WorldCover v200 2021 `https://esa-worldcover.s3.amazonaws.com/v200/2021/map/`;
  ISRIC SoilGrids 250 m `https://files.isric.org/soilgrids/latest/data/` (the REST API is paused;
  the file server works).
- **Baseline model, public:** NASA LHASA v2.1 trained booster `model.json` and the operational
  `lhasa.py` at https://github.com/nasa/LHASA (licence NOASSERTION, to be read before reuse);
  static layers at https://gpm.nasa.gov/sites/default/files/data/landslides/static.zip. Training
  code is explicitly not released.
- **The Korean labels work, and they are a file, not an API** (owner plus main session,
  2026-12-17). data.go.kr 15125006 downloaded as `산림청_최근 5년간 전국 산사태 발생 이력_20250101.zip`:
  5,118 landslide rows over 2021-2025, 96% with a 리-level address, and the `재난구분` column carrying
  24 event windows such as `2023-07-09~07-19 호우`. The project is **no longer blocked on a key**.
  The safetydata.go.kr `DSSP-IF-00134` key would upgrade window to day and 리 centroid to point, and
  is still worth having, but the owner's registration there is stalled and nothing waits on it. KOGL
  type 3, so the raw file is gitignored and only aggregates are ever published.
- **IMERG works now** (owner, 2026-12-17). An Earthdata account exists and its credentials are in
  the owner's `~/.netrc` at mode 600; no extra application authorisation was needed. Crucially
  **OPeNDAP subsetting works**, so no global file is ever downloaded: one request returns one cell,
  e.g.
  `https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGHH.07/<YYYY>/<DOY>/3B-HHR.MS.MRG.3IMERG.<YYYYMMDD>-S<HHMMSS>-E<HHMMSS>.<MMMM>.V07B.HDF5.ascii?precipitation[0:1:0][<lon_idx>][<lat_idx>]`
  with `precipitation[time=1][lon=3600][lat=1800]`, `lon_idx = round((lon+179.95)/0.1)`,
  `lat_idx = round((lat+89.95)/0.1)`, values in mm/h. **IMERG is therefore a real baseline, not an
  optional extra**, and the path is `GPM_3IMERGHH.07` for Final and `GPM_3IMERGHHE.07` for Early.
  Bulk pulls run on the GCP VM, not on this machine.
- **ERA5 total precipitation**, the no-account comparator, now a third arm rather than a fallback:
  `gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3`, anonymous, hourly,
  0.25 deg, `total_precipitation` in m, chunks (1, 721, 1440) (P10, verified). It keeps the
  "reproducible with no account at all" claim true even though IMERG now works.
- **Compute:** none beyond this machine and one CPU VM. The owner's $1,000 TPU Builders credit
  and their v5e quota
  are **not used by this project** after the rescope; the quota details are kept in `docs/notes.md`
  with the parked TPU track.
- **Region note:** PARDIG's bucket is in
  **US-EAST1**. The Korea predictor extraction is small enough to run on this machine (P2, P6, P11),
  so no extraction VM is needed; the one VM in the budget is for the IMERG and ERA5 comparator pull,
  which is request-bound and belongs in-region.
- **Local probe environment:** `.venv` (Python 3.15, xarray 2026.12.0, zarr 3.4.2, gcsfs, rasterio),
  `requirements-probe.txt`.

## Audience

Google AI/TPU community (TPU Tech Talks, TPU Builders, AI GDE lists) and bzantium.github.io
readers. They care about: new open DeepMind data used for something that matters, and an honest
evaluation with numbers, including a null one. A second, smaller audience: people who
work on landslide hazard, who will immediately ask about labels and about spatial scale.

## Pitch

"PARDIG is a better rain map than IMERG. NASA's global landslide nowcast runs on IMERG. We put all
three open rain products through the same simple landslide model for Korea and measured whether the
better rain map actually finds more real landslides, at the scale where it can. The answer may well
be no, and that is the post."

**One question:** does PARDIG find more real Korean landslides than IMERG Final, IMERG Early and
ERA5, given the same model (a 30 m terrain and surface susceptibility times a rainfall trigger,
evaluated at 0.1 deg and daily)? **A null result is publishable** and is the likeliest outcome.

## Why this platform

- PARDIG is the **only** open 10-year, 15-min, global precipitation record with this skill level
  (against JMA radar over Japan, CSI 0.51 at 1 mm/h and 0.38 at 4 mm/h, against IMERG Final's 0.37
  and 0.29; over the wider East Asia domain 0.51 at 1 mm/h and 0.36 at 4 mm/h, which is the same
  product scored on a different region, not a second measurement of Japan). **Neither figure is
  Korea**: no published evaluation scores PARDIG against Korean gauges, which is part of why R22's
  five-event check matters and part of why its caveats matter. IMERG is the product every global landslide system uses, and it needs an account.
- The **rechunked timeseries store** makes a 10-year antecedent-rainfall feature set for a whole
  country cheap: one chunk returns 10 years for a 0.5 deg tile (P1: 0.05 s warm, P2: ~2 s per tile
  cold, 12.6 MB kept per event neighbourhood).
- Frequency bias stays near unity to 25 mm/h over Japan (paper), so **percentile features computed
  on PARDIG's own distribution are well defined**, which is what the design uses.
- The Google blog asks for exactly this, verbatim: "we're excited to partner with, and enable, the
  community in exploring improved models for floods, landslides, and drought, especially in regions
  without dense ground radar networks."
- The landslide labels, unlike rainfall nowcast targets, are **independent of PARDIG**. That is
  this project's main advantage over the rain-nowcast alternative: nothing in the evaluation is
  scored against the model that produced the inputs.

## What comparable products are used for

1. **NASA LHASA v1** (Kirschbaum & Stanley 2018, doi:10.1002/2017EF000715): a 7-day
   inverse-square-weighted Antecedent Rainfall Index, thresholded at each pixel's **95th
   percentile** of its own 2000-2014 history, crossed with a 5-class static susceptibility map;
   two output classes at ~1 km, every 30 min, 50N-50S. TPR at a 1-day match: 24-27% at 1% FPR on its
   own inventory. (The "45%" quoted for v1 below is a different evaluation, v1 re-run by the v2
   authors on the v2 validation set; the two v1 numbers are not comparable.)
   Authors: "not meant to be used as a warning or forecasting system."
2. **NASA LHASA v2** (Stanley et al. 2021, doi:10.3389/feart.2021.640043): XGBoost,
   **max_depth 2, 300 trees**, 7 features (daily rain divided by the pixel's 99th percentile,
   unweighted 2-day antecedent sum, SMAP soil wetness, snow mass, max slope, distance to faults,
   lithologic strength), monotone constraints, every feature forced to interact only with rainfall.
   95,957 training and 3,555 validation landslides. **TPR 93% vs v1's 45% at the same global false
   positive rate** (threshold 0.12). Per-inventory TPR varies wildly: Australia 34%, GLC 17%, Rio
   de Janeiro 0%. The shipped v2.1 booster has 6 features (PGA replaces fault distance, snow
   dropped).
3. **LHASA-F** (Khan et al. 2022, doi:10.3389/feart.2022.878996): 1-3 day forecasts on GEOS-FP at
   1 km. **No published hit-rate verification**, only correlation with the nowcast (0.30-0.47).
4. **Korea's operational KLES** (Korea Forest Service 산사태정보시스템): a **tank model** soil water
   index driven by KMA's 5 km 동네예보, computed hourly per 읍면동; 주의보 at 80%, 예비경보 at 90%,
   경보 at 100% of a regional threshold (11 regions, published thresholds 59-130 mm). Legal
   warnings are issued by 시장/군수/구청장 at 시군구 level. Rainfall-only criteria (연속강우량 200 mm
   etc.) were retired around 2012-2013. Its published skill for 2013-2023 is **hit rate ~92.9% with
   false alarm ratio ~84.3%** (Eu et al. 2025, doi:10.1007/s10346-024-02445-z), which is the number
   our own false-alarm rate has to be read against. **Its documented worst failure is ours too:** in
   August 2014, 36 of 72 landslides in Busan and Ulsan got no prediction at all, because the
   forecast rainfall driving the index was over 50 mm/h below what was observed.
4a. **Korean rainfall thresholds** worth reproducing on PARDIG (listed here because they sit with
    KLES above, not because they are a separate system): `I = 34.74 D^-0.56` (warning) and
   `I = 59.28 D^-0.64` (alarm) from 247 events 1999-2018 (Lee et al. 2019,
   doi:10.9798/KOSHAM.2019.19.5.225), and the MAP-normalised `I_MAP = 0.006 D^-0.26` from 613 events
   1963-2018 (Kim et al. 2021). Brunetti et al. 2018 (doi:10.1016/j.rse.2018.03.016) did exactly
   this ground-versus-satellite threshold comparison for Italy; nobody has done it for Korea.
5. **Korea's published ML susceptibility** (Lee et al. 2025, doi:10.1007/s10346-025-02513-y):
   nationwide 100 m, 4,215 landslides 2016-2022. The inventory was **not public**: the authors
   geocoded Korea Forest Service Tier-3/4 administrative names and adjusted them by visual
   interpretation, and replaced event periods with the day of maximum rainfall. Lee & Lee 2024
   (doi:10.1186/s40677-024-00271-y) independently reports the same: addresses only, geocoded from
   the cadastral map, 4,347 points 2011-2020.
6. **Independent criticism of LHASA** (Kassem et al., NTRS 20260002784, with LHASA's own authors):
   against 71,431 mapped Hurricane Maria landslides, pixel-wise precision is 39-43% with a false
   positive rate up to 99% at low thresholds, and the paper admits training-validation overlap for
   large events.
7. **The prior that matters most** (Stanley et al. 2025, doi:10.1175/JAMC-D-25-0021.1): NASA
   retrained LHASA on IMERG V6 vs V7. V7 "produced statistically significant improvements in
   landslide prediction ... Despite these positive changes, **the magnitude of improvement was
   modest**." This is the closest published answer to our research question and we expect a similar
   outcome; the design makes a null result publishable.

## What the research changed

- **The labels work, and the schema lied about them.** From data.go.kr 15125006's auto-generated
  OpenAPI spec (`https://infuser.odcloud.kr/oas/docs?namespace=15125006/v1`) the columns are 연도,
  순번, 재난구분, 시설구분_등급, 상세주소_시도/시군구/읍면동/리, 피해물량(ha), which reads as "no date
  beyond the year, no coordinates", and that is what this brief said for most of a day. **Reading the
  actual downloaded file changed the verdict:** 5,118 rows over 2021-2025, 96% with a 리-level
  address, and `재난구분` is not a category but the **event window** (24 values, e.g.
  `2023-07-09~07-19 호우` with 676 rows, `2025-07-16~07-20` with 2,599; typhoon windows named rather
  than dated and mapped to known dates). **Changed:** 15125006 is the primary label source, the unit
  of analysis is a **cell-window** rather than a cell-day because that is the resolution the records
  have, the safetydata.go.kr key drops from blocking to an optional upgrade, and a geocoding step
  (리 to centroid, R24) joins the critical path. The general lesson is worth the embarrassment: read
  the file, not the schema.
- **A global, independent inventory is reachable anonymously.** NASA COOLR's NCCS host is
  IPv6-only, but the Earthdata GIS portal mirror answers over IPv4 (R5, verified by us): 40,154
  event points, 14,750 report points, 22,421 polygons, **159 mapped points in Korea for
  2023-07-15** (the Yecheon/Bonghwa event) with coordinates. **Changed:** Korea has an independent
  label set for at least one event even if every Korean portal fails, so the "what actually
  happened" beat and the label-free sanity checks are safe; and a global pretraining or
  co-training track is possible.
- **Rainfall alone cannot localize a landslide at 0.1 deg (P6, our probe).** On 2023-07-15, PARDIG
  1-day accumulation separates the 10 cells that produced COOLR's mapped landslides from cells
  elsewhere in Korea with AUC 0.92-0.95, but **against cells in the same 0.5 deg tiles the AUC is
  0.79 for 1-day, 0.43-0.54 for 3-day and 0.26-0.42 for 7-day** (7-day rain was *higher* at
  neighbouring cells that did not slide). **Changed:** the product is explicitly a
  **susceptibility x trigger** decomposition, the trigger is evaluated at the scale PARDIG can
  resolve (a region-window), and every figure ranks relative hazard rather than claiming a cell-level
  probability. Antecedent windows longer than 3 days are demoted to supporting features.
- **The "PARDIG underestimates Korean rain by 2-3.5x" framing is wrong, and the correct framing is
  harder.** The paper reports near-unity frequency bias (0.8-1.3) to 25 mm/h over Japan, and the
  closest Korean measurement (IMERG V07 against 413 AWS stations, Jung et al. 2026,
  doi:10.3741/JKWRA.2026.59.8.921) gives a bias ratio of 1.03-1.13 with a variability ratio of
  0.675-0.741. The error is **variance deficit and spatial misplacement**, not a scale factor: in
  July 2025 IMERG got the total about right while losing a 600 mm band near 35.3N completely.
  **Changed:** rainfall features are normalised by each cell's own distribution (LHASA's convention)
  and PARDIG millimetres are never presented as observed rainfall; but the design no longer claims
  the percentile transform *fixes* the bias. A monotone transform cannot repair severity ordering
  that spatial aggregation has already scrambled (Marra et al. 2017: aggregation overestimates mild
  events and underestimates severe ones), nor misplacement. This is named in the post as the work's
  honest failure point, and PARDIG's native 15-min resolution is kept throughout, because daily
  aggregation inflates event duration about sevenfold in published comparisons.
- **The Korean literature does not support long antecedent windows.** Only ~5% of Korean landslides
  are attributable to antecedent rainfall once recession is accounted for (Kim et al. 2021); the
  3-day sum carries the highest odds ratio (Lee et al. 2012); the published KLES tank parameters
  imply an effective memory of 4 h to 2.9 days. **Changed:** 15 and 30-day windows are out of the
  default feature set, 1/3/5-day are in, and anything longer is an experiment. Our own P6 found
  7-day rain worse than chance against same-tile negatives, so this was converging anyway.
- **Korea's operational index is fully reproducible, not just citable.** The KLES two-tank model's
  equations, all eight parameters for each of eleven regions, and each region's threshold (59-130
  mm) are published (Lee et al. 2015, doi:10.9798/KOSHAM.2015.15.6.213, plus 산사태정보시스템).
  **Changed:** `B2` is the real KLES index driven by PARDIG rather than a "KLES-style" approximation,
  and the comparison is against KLES's own published skill (HR ~92.9%, FAR ~84.3% for 2013-2023).
- **The evaluation plan had three errors the literature caught.** Case-control undersampling at
  1:200 was wrong (all negatives with weighting wins, and the ratio shifts the learned rainfall
  response); ROC-AUC and Brier are near-uninformative at this base rate (ROC 0.81-0.86 against PR
  0.18-0.32 on the same data); and a 2x2 contingency table over administrative units is not
  interpretable when most "false alarms" mean nobody reported. **Changed:** all negatives with
  weighting plus a King & Zeng prior correction; detection at a fixed warning budget and PR-AUC with
  log loss as the headline; the missed-alert fraction `MFB < 0.25` as the operability bar; and the
  multi-day label window reported as **one sensitivity row** (the chosen window plus and minus one
  day), because published work moved POD from 0.00 to 1.00 on fixed data by changing aggregation
  parameters alone. The full EDuMaP duration matrix and the full parameter sweep were parked by
  review D1-10 and are listed in `docs/notes.md`.
- **PARDIG really does look better than IMERG over Korean disasters, on a small sample.** The owner
  ran both products at the nearest 0.1 deg cell for the UTC day of five events: Seoul 2022-08-08
  PARDIG 176 mm/day and peak 60.2 mm/h against IMERG Final 105.5 mm and 16.4 mm/h (observed roughly
  380 mm, 141 mm/h); Cheongju 2023-07-14 140 / 23.0 against 87.4 / 14.4; Yecheon 2023-07-14 61 / 9.5
  against 78.1 / 15.5 (observed 200+ mm); Gapyeong 2025-07-19 95 / 29.9 against 34.5 / 23.0
  (observed 170+ mm); Pohang 2022-09-05 106 / 20.1 against 87.8 / 18.1 (observed 300+ mm). PARDIG is
  closer on four of five and much less damped at the peak; IMERG wins only at Yecheon; **both
  underestimate heavily**. **Changed:** the premise is supported well enough to build on, and the
  design states the caveats every time it is quoted: n = 5, a point against a 10 km cell, "observed"
  figures are approximate press values not yet checked against KMA stations, and PARDIG was trained
  partly to fix satellite bias, so this is not an independent test. The real test remains landslide
  detection.
- **Three things are genuinely missing from the literature**, and this build can supply them: an
  ablation of susceptibility as a multiplier versus as a feature versus absent, on one Korean
  dataset; a ground-gauge versus satellite threshold comparison for the same Korean inventory; and
  the effect of a percentile or quantile remapping on landslide POD and FAR, which nobody appears to
  have measured. These are the honest novelty, more than "first on PARDIG".
- **Global self-supervised pretraining on 9 TB is not a defensible headline.** The comparable
  evidence: ClimaX pretraining gains 3-4% RMSE; Prithvi-100M gains 0.6 IoU on floods; and
  Prithvi-EO-2.0-600M (58,000 A100 hours) **ties a plain U-Net on landslide detection** (70.4 mIoU
  each), winning only in a 100-label regime. PANGAEA finds geospatial foundation models do not
  consistently beat a supervised U-Net. Meanwhile spatial cross-validation moves landslide AUC by
  6-18% versus random splits, which is an order of magnitude larger than the effect we would be
  measuring. **Changed:** first to one honest, label-count-gated experiment
  instead of a 9 TB self-supervised stage, and then, at the owner's Gate A rescope, **out of the
  project altogether**. `M-tab` is the only model, which is also the right shape for the question:
  holding the model fixed is what makes the rainfall swap interpretable.
- **Copernicus DEM is a surface model, not a terrain model** (canopy and buildings), and our own P3
  shows 120 m slope understates 30 m slope badly (Yecheon: mean 9.2 vs 13.0 deg; fraction over 25
  deg 0.014 vs 0.106). **Changed:** terrain predictors are computed at native 30 m and then
  aggregated, never from a decimated DEM, and the canopy bias is a stated limitation.
- **Terms are not symmetrical.** PARDIG, WorldCover and SoilGrids are CC BY 4.0; Copernicus DEM has
  its own licence with a mandatory modified-data attribution, a liability sentence and a
  no-endorsement clause; the label API is **KOGL type 3 (출처표시 + 변경금지)**. **Changed:** the
  repo and the post never redistribute label points or a derived label file, only aggregate
  statistics and model outputs (Gate A question Q3).

## Scenario (the post's figures)

Rescoped 2026-12-17 from six demo beats to four figures in a post. Beat 1 (today's hazard map) and
beat 6 (the TPU run) are cut with the demo; beat 5 becomes the post's data table rather than a
page panel.

1. **The swap.** The headline figure: the same model, same features, same folds, same days, with
   the rainfall input changed. PARDIG against **IMERG Final** (the product the quoted CSI numbers
   compare), **IMERG Early** (what LHASA actually runs on) and **ERA5** (the arm anyone can
   reproduce with no account). Detection at a fixed warning budget and PR-AUC, with 95% CIs over
   storms. **If the intervals overlap, that is the figure and that is the post.** The owner's
   5-event spike shows PARDIG closer to observed than IMERG Final on 4 of 5 Korean disasters and
   much less damped at the peak, which is why the question is worth asking, but the post carries
   the caveats with the number (n = 5, a point gauge against a 10 km cell, press-value observations,
   and PARDIG trained partly to fix satellite bias): it says "here is why we asked", not "here is
   the proof".
2. **What actually happened.** The 2023-07-15 Yecheon event: the model's map for that day with
   NASA COOLR's 159 independently mapped landslide points on top. This is the one place a reader
   sees the model against something nobody in this project produced. For more recent events any
   panel is **aggregate only** (events per 시군구 on the day), because the Korean records are
   KOGL type 3.
3. **Where rain stops being enough.** The P6 result as a figure: rainfall ranks the region but not
   the cell. Same-tile AUC 0.79 at 1 day, 0.43 at 3 days, 0.26 at 7 days, against 0.95, 0.88 and
   0.88 for distant cells. This is the honest limit of a 0.1 deg rainfall product for a hillslope
   process, and it belongs in the post whichever way the headline goes.
4. **Every input is open.** A table of every layer with its URL and licence, and the one command
   that rebuilds all of the predictors from anonymous sources with no account. Only the labels need
   a key, and they are never republished.

## Success criteria

Rescoped 2026-12-17: **S5 (serving), S6 (the page) and S8 (TPU) are withdrawn** with the demo scope.
S1, S2, S3, S4 and S7 stand unchanged, and S3 is now the whole point rather than one beat of six.
**Superseded by `docs/plan.md` after the P2 plan review:** S2's `B2` (KLES) and `B2b` clauses (E12
and E17 parked), and S4's leave-region-out by 시도 (the spatial view is 1 deg blocks, E8), the
provenance breakdown (E16, one provenance) and the reliability diagram (E14 dropped). Where S2-S4
and the plan disagree, the plan wins.


- **S1 (label gate, M0, blocking):** from the chosen label source, one documented command produces
  a label table with, for each landslide, an event window and a location resolving to a point or a
  리, plus a geocoded centroid with its source, licence and the 리 polygon diameter recorded.
  **Measured 2026-12-17 on the file the owner downloaded: 5,118 rows, 2021-2025, 96% with a
  리-level address, 24 event windows. That passes the full rung**, so S1 is now a confirmation plus
  the geocoding check (R24) rather than the coin flip it was at Gate A. The share of events on cells
  with mean 30 m slope >= 10 deg is reported as a diagnostic, not a pass condition: these are damage
  records, so roadside and valley-bottom entries are expected, and a low share is a measured
  property of the inventory the evaluation has to handle. 100-499 events or < 3 years means the
  reduced plan (시군구-window only); < 100 means the case-study rescope.
- **S2 (the trigger works):** at the labelled spatial unit and daily resolution, PARDIG features
  plus static predictors beat `B1` (the LHASA v1 ARI-percentile rule), `B2` (the published KLES tank
  index) and `B3` (static susceptibility with no rainfall) on **detection rate at a fixed warning
  budget** and on **PR-AUC**, with log loss as the proper score and paired bootstrap 95% CIs over
  **storms** excluding 0. `B2b` (the Korean I-D warning curve on PARDIG) is reported alongside but
  is not a pass condition. ROC-AUC and Brier appear only in a footnote, because at this base rate
  they barely move (published: ROC 0.81-0.86 against PR 0.18-0.32 on the same data). Never reported
  as accuracy.
- **S3 (the research question):** the same pipeline run with the rainfall input swapped, reporting
  the difference in detection at the fixed warning budget and in PR-AUC with 95% CIs over storms.
  Primary comparator **IMERG Final** (the product the quoted CSI numbers compare), with **IMERG
  Early** as the operational variant because that is what LHASA runs on, and **ERA5** as the
  no-account arm so the result is reproducible by someone with no Earthdata login at all. **A null or negative result passes this criterion** as long as
  the CI is reported and the comparison is fair (same features, same folds, same tuning budget,
  both products' percentile tables computed on the same period).
- **S4 (honest evaluation):** every headline number comes from leave-region-out spatial CV (by 시도)
  **and** leave-storm-out **and** a temporal holdout (train <= 2023, test 2024-2025), with the
  random-split number shown beside them to quantify the optimism. A reliability diagram is
  published. Skill is broken out by label provenance. No number in the README or the post comes
  from a random split alone.
- **S7 (open and reproducible):** from a fresh clone, one documented command rebuilds every
  predictor from anonymous sources with no account; only the label fetch needs a key, read from the
  environment. A secret scan of the repo and its history is clean.

## Deliverables

Chosen by the owner at Gate A, 2026-12-17: **the blog post** (the deliverable, slug decided at the
draft stage); **the private companion repo + README**, so every number in the post traces to a run;
and the **platform feedback draft** for the DeepMind data team (PARDIG is new and we have concrete
findings, including the IPv6-only COOLR host, the live store's one-global-chunk-per-frame layout,
and the areal-versus-point framing). The page, the recording script and the Tech Talk abstract were
all declined with the demo scope.

## Confidentiality terms

- PARDIG and SatWeave: **CC BY 4.0**, no access request, "Both the historical archives and
  near-real-time streams for PARDIG and SatWeave are licensed under CC BY 4.0" (disclaimers page).
  The restrictive GDM Real-Time Weather Forecasting Experimental Data terms **do not apply** (they
  cover data "less than 1 hour ago and the future"; PARDIG's newest frame is ~2 h old).
  Required: cite Shalev et al. 2026 (arXiv:2611.13941) and carry the attributions list (ECMWF,
  NASA, JAXA, NOAA, EUMETSAT, JMA and others) including the mandatory Copernicus and ECMWF
  pass-through notices.
- PARDIG disclaimer, verbatim, to be mirrored in the post: "Estimates and model outputs are
  provided 'as-is' for informational and research purposes and don't constitute official weather
  observations, forecasts, watches, or warnings. ... For the protection of life and property, never
  rely on PARDIG as a sole source of information and always defer to official alerts and advisories
  from your national meteorological service and local emergency authorities."
- Copernicus DEM GLO-30: its own licence, not CC. Because we modify it, Article 6(b) applies
  verbatim: "produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and
  Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights
  reserved"; plus 6(c) "The organisations in charge of the Copernicus programme by law or by
  delegation do not incur any liability for any use of the Copernicus WorldDEM-30"; plus 6(d), no
  implying official endorsement.
- ESA WorldCover v200: CC BY 4.0, "(c) ESA WorldCover project 2021 / Contains modified Copernicus
  Sentinel data (2021) processed by ESA WorldCover consortium", cite Zanaga et al. 2022.
- SoilGrids: CC BY 4.0 (stated in the data README), cite Poggio et al. 2021 "through ISRIC - WDC
  Soils".
- Label API (safetydata.go.kr): **KOGL type 3, 출처표시 + 변경금지**. Treated strictly: no
  redistribution of label points or any derived label file, in the repo or in the post.
- NASA LHASA repo: licence is `NOASSERTION`; read `LICENSE.pdf` before reusing any code or the
  booster (blocker row R10).
- Owner's run limits: repo local only, no remote, nothing public, no posts, no email, no contact
  with Google or Korea Forest Service, until the owner says so.

## Budget

Cap **USD 30** (owner's decision at Gate A, 2026-12-17), of which the only billable item is one CPU
VM for the IMERG and ERA5 pulls at USD 10-25. **No TPU**: the earlier USD 180 cap and USD 60 TPU
sub-cap are withdrawn with the demo scope. Everything else runs on this machine at no cost, measured
rather than assumed: the Korea extraction, the 30 m terrain build (about 4.2 minutes for 32 tiles at
713 MB peak, extrapolated from the one tile P11 built in 7.9 s), the feature tables, `M-tab` and the
baselines. Breakdown in `docs/design.md`. Calendar: about a week of agent time.

## Non-goals

Official warnings or alerts of any kind; evacuation advice; beating KLES or LHASA; cell-level or
slope-level predictions (P6 shows the rainfall cannot support them); absolute probability as the
headline number anywhere; a global product;
any national data that needs an application with a stated purpose (the Forest Service 산사태위험지도
and its 9 factor rasters are **out of the design**, decided by the owner 2026-12-17); a mobile app;
user accounts, user input, or anything served.

## Repo

`korea-landslide-hazard` (working). Proposed final name: **`korea-landslide-pardig`**
(reads as the post slug too). Alternative: keep `korea-landslide-hazard`. Owner decides at Gate A.

## Going public

Not yet. The repo stays private and local until the owner says otherwise; the post is drafted here
and published only on the owner's decision.

## Gate A

- **Compute cap:** this machine's CPU, plus at most USD 30 in total (one us-east1 CPU VM allowed
  for the comparator pulls and never needed); no TPU, no GPU. The owner set no hour limit; the plan
  estimates about 5 CPU hours in all (`docs/plan.md`).
- **Approved: 2026-12-17, as a rescope.** The owner approved the research question and the label
  gate but **rescoped the project from a demo to a small research blog post**. Everything that made
  it a demo is cut: live serving, the hourly timer, the hazard map page, and the TPU track. They are
  parked in `docs/notes.md`, not deleted.
- **Budget cap: USD 30**, enough for one CPU VM to pull IMERG and ERA5. **No TPU.** The previous
  USD 180 cap and USD 60 TPU sub-cap are withdrawn.
- **Deliverables:** a blog post (slug decided at the draft stage), the private companion repo with
  its README, and the platform feedback draft for the DeepMind data team. No page, no recording
  script, no Tech Talk abstract.
- **Labels:** the owner has signed up at safetydata.go.kr and is requesting the `DSSP-IF-00134` key.
  They also downloaded the 15125006 CSV (5-year history); the main session is checking locally
  whether it carries dates or coordinates and will report. **S1 stays the first gate** either way.
- **Repo:** `korea-landslide-hazard` kept for now, local and private. The post slug is a separate
  decision at draft time.
- **Accepted as proposed:** the strict reading of KOGL type 3 (no label points and no derived label
  file ever republished, aggregate figures only) and relative ranking rather than absolute
  probability wherever a per-cell number is shown in a figure.
- **Build approved: 2026-12-17.** The owner approved starting Phase 2 on the rescoped post at the
  **USD 30 cap with no TPU**. One small CPU VM in us-east1 (the owner's own project) is the single billable item allowed, for the comparator pull only, to be
  deleted as soon as its pull finishes and its cost recorded in `docs/ledger.md`. IMERG credentials
  stay on this machine and are never copied to a VM; if the pull needs them it runs here over
  OPeNDAP, which is a few KB per request.
- **Forecast lead-time section approved: 2026-12-17.** One short section and one figure asking how
  much landslide detection survives when observed rainfall is replaced by forecast rainfall at 1, 2
  and 3 days of lead, at the same warning budget. It runs on anonymous WeatherBench2 archives only:
  `gs://weatherbench2/datasets/fgn/2022-1440x721.zarr` (WeatherNext 2, 2022, 64 members, CC BY 4.0,
  covering the 6 windows in 2022) and `gs://weatherbench2/datasets/ifs_ens/2016-2024-1440x721.zarr`
  (ECMWF ENS, 50 members, **TIGGE terms: research and education only**, covering 22 of 24 windows).
  Measured cost: about 7.5 s and 207 MB per initialisation-and-lead chunk, so roughly 45 minutes
  and USD 0 for the whole arm. No forecast-climatology percentile is computed and the post says
  why.
- **WeatherNext data access: pending.** The owner submitted the access form on **2026-12-17** for
  CC BY 4.0 historical data only, ticking WN3 GCS Zarr, WN3 BigQuery and WN2 GCS Zarr; approval
  usually takes about seven days. **Nothing waits on it.** The lead-time section is built on the
  anonymous archives above, and WeatherNext 3 for 2024-2025 is an extension to add only if access
  arrives before the post is finished.
- **Real-time is out of scope by the terms, not by choice.** WeatherNext's real-time terms list
  Korea among restricted countries, so the lead-time section is a backtest on an open archive and
  the post states that plainly rather than implying a deployable warning system.
