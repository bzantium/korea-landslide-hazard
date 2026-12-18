# Feedback for the PARDIG team

Draft. Written from one downstream study: swapping PARDIG for IMERG and ERA5 inside a landslide
detection model over Korea, 2021-2025, using Korea Forest Service damage records as labels. Every
number below came out of this repo's own runs and the probe scripts in `spikes/`.

Nothing here has been sent. Sending it is the owner's call.

## What worked without any help

- **Anonymous read, first try.** `gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr`
  opened over anonymous `gcsfs` in 2.4 s. No account, no quota request, no form. For a study whose
  entire point was that a hazard model should be reproducible by anyone, this mattered more than
  any single feature.
- **The rechunked-as-timeseries store is the right product to publish.** Chunks of
  (350657, 5, 5) mean a ten-year series at one cell reads in 0.05 s. Pulling the whole Korea box
  for a decade of daily statistics took 109 s and 3.6 GB decoded. Against the archive layout's
  (4, 1801, 3600) chunks the same work would have meant reading the globe 350,000 times. Keeping
  both layouts is the single most useful thing the dataset does for downstream users.
- **The documented 75 mm/h cap is real and is hit.** The maximum value seen anywhere in ten years
  over Korea is exactly 75.0 mm/h. Documenting it meant we could interpret it rather than file a
  bug.

## What cost us time

1. **Coordinates are not on their nominal values.** `lon.min()` reads 125.49999999999999, so
   `sel(lon=slice(126.0, 126.5))` silently drops the cell centred at 125.99999999. We tiled the
   Korea box by coordinate slices and lost 348 cells, six entire longitude columns, as all-zero
   over ten years. It was caught only because a known event (Seoul, 2022-08-08) read 0.0 mm at its
   own cell while the surrounding 3x3 read 162.6 mm. A sentence in the dataset card, or
   coordinates snapped to their nominal values on write, would prevent this for everyone who
   subsets by region, which is most people.

2. **Units are m/h, which is unusual for precipitation.** `m h**-1` is correct and documented, but
   every precipitation product a hazard modeller has previously used is in mm/h or mm/day, so the
   factor of 1000 is a trap that produces plausible-looking output. A `units` check in the quickstart
   that prints an actual rain rate would catch it.

3. **Latitude is stored south-up and longitude 0-360.** Both documented, both fine, both the kind
   of thing that silently produces a mirrored map. Worth a line in the card with a one-line
   `xarray` snippet that puts a user on a conventional grid.

## What we could not answer, and would like to

- **Is the skill advantage there over Korea?** The headline CSI figures (0.51 against IMERG's 0.37
  at 1 mm/h) are scored against JMA radar over Japan. Korea has a dense AWS network and KMA radar,
  and Korean convective extremes are among the heaviest anywhere; the Seoul 2022-08-08 event put
  141 mm in an hour. A published verification over Korea, or just a statement of how far the Japan
  result is expected to travel, would let downstream users cite the skill claim honestly instead
  of hedging it the way this repo has to.

- **Sub-daily information is the thing that actually differs, and it is hard to use against daily
  baselines.** PARDIG's 15-minute step is its clearest structural advantage over the IMERG and
  ERA5 daily products, but a like-for-like comparison has to throw it away, because the baselines
  have no sub-daily features to match. The one probe where sub-daily survived is the interesting
  one: separating a landslide cell from its own neighbours within a single storm, peak hourly
  intensity held AUC 0.854 while 7-day accumulation fell to 0.259. If the team ever publishes a
  comparison that keeps the sub-daily axis, that is where we would expect PARDIG to show its
  advantage most clearly.

## One concrete request

A short "subsetting a region correctly" section in the dataset card, covering the three items in
part 2 above (nominal coordinates, m/h, south-up latitude and 0-360 longitude) with a runnable
snippet. All three bit this study, each cost at least an hour, and each would have been a sentence.
