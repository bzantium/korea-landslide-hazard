# PARDIG against IMERG under one landslide model, on 24 Korean storms

This repo holds a fixed landslide model and its features, swaps only the rainfall product (Google
DeepMind's PARDIG for NASA's IMERG, which the LHASA nowcast runs on), and counts how many of the
9 km cells hit by the Korea Forest Service's 2021-2025 landslide damage records each version flags. PARDIG catches more
against every negative set and on every metric tested (one 2% budget result is within noise), but
inside a 50 km block neither product ranks the failing 9 km cells much better than terrain alone.
The story is in [the blog post](https://bzantium.github.io/posts/korea-landslide-hazard/); this is
the code and results behind it, not a landslide warning system or a library.

## Results at a glance

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/figures/swap-detection-dark.png"><img alt="PARDIG minus IMERG Final with the same landslide model, all non-event blocks as negatives: detection at 1% +0.184, at 2% +0.062 (interval includes zero), at 5% +0.042, PR-AUC +0.205." src="docs/figures/swap-detection.png"></picture>

PARDIG minus IMERG Final for one gradient-boosted model, scored on storms it never saw, with a 95%
bootstrap interval over the 24 storm windows. Every run is CPU only (12-core x86_64 desktop under
WSL2, no accelerator).

| other product, negative set | det@1% | det@2% | det@5% | PR-AUC |
|---|---:|---:|---:|---:|
| IMERG Final, all non-event blocks | +0.184 [+0.024, +0.506] | +0.062 [-0.020, +0.231] | +0.042 [+0.001, +0.119] | +0.205 [+0.052, +0.274] |
| IMERG Final, rain-matched on ERA5 | **+0.305** [+0.042, +0.470] | +0.126 [+0.044, +0.350] | +0.069 [+0.004, +0.186] | **+0.233** [+0.038, +0.310] |
| IMERG Early, all non-event blocks | +0.230 [+0.074, +0.345] | +0.176 [+0.026, +0.275] | +0.052 [+0.015, +0.152] | +0.182 [+0.040, +0.276] |
| IMERG Early, rain-matched on ERA5 | +0.255 [+0.041, +0.390] | **+0.200** [+0.082, +0.346] | **+0.122** [+0.027, +0.258] | +0.230 [+0.038, +0.335] |

`det@X%` is the share of landslide cell-windows caught when the top X% of all 226,728
cell-windows is flagged; a difference of +0.18 is 18 more of every 100 landslide cell-windows caught (one cell-window can
hold many records). Largest
difference per column in bold. Inside a half-degree block the AUC is 0.649 for PARDIG, 0.624 for
IMERG Final and 0.588 for terrain alone, and the PARDIG minus IMERG Final gap there is +0.024
[-0.005, +0.059]. Every number, with the run tag it came from (`cpu-20261217h`), is in
[docs/results.md](docs/results.md).

## Reproduce

A CPU machine with about 8 GB of RAM and Python 3.15. The daily rainfall, terrain and window
feature files in `results/features/` are committed with their provenance (`*_meta.json`), so a
rerun starts from the labels. Those you download yourself from data.go.kr
([dataset 15125006](https://www.data.go.kr/data/15125006/fileData.do)), because their licence
(KOGL type 3) does not allow redistribution. The download is a zip holding a CP949-encoded CSV;
the loader reads either as served. The label scripts also write count-only summaries to
`results/labels_summary/`, which are committed, so you can check your labels against them.

```bash
git clone https://github.com/bzantium/korea-landslide-hazard && cd korea-landslide-hazard
uv venv --python 3.15 && uv pip install -r requirements.txt   # https://docs.astral.sh/uv/
source .venv/bin/activate
python labels/load_kfs_csv.py <the downloaded .zip>       # or the CSV in it; writes labels/raw/ (gitignored)
python labels/geocode_ri.py                               # place each record at its village (OSM, KOSTAT)
python labels/check_labels.py                             # prints whether the labels can answer the question
python rain/extract_forecast.py --source ifs_ens          # ECMWF ENS, not redistributed here (TIGGE terms), about 23 min
RUN_TAG=cpu-$(date +%Y%m%d) bash scripts/run_all.sh      # every evaluation, about 20 min
python eval/write_results.py                              # docs/results.md from that run tag
python figures/make_figures.py                            # docs/figures/, light and dark
python figures/cover.py                                   # the post's cover candidates
```

The committed feature files make the download about 165 MB. They are all committed except the ECMWF
ENS forecast file for the forecast arm, which its terms (TIGGE, research and education only) keep
out of the repo; the extract line above rebuilds it anonymously from the public WeatherBench2
archive.

`scripts/run_all.sh` refuses to run on uncommitted code, writes every result to
`results/raw/$RUN_TAG/` with a `_meta` block, and appends the tag, commit and machine to
`results/env.tsv`.

To rebuild the committed inputs as well (about two hours over the network; IMERG needs a free
NASA Earthdata login in `~/.netrc`, which this code passes to `curl --netrc` and never reads):

```bash
python static/build_terrain.py                       # Copernicus DEM GLO-30, 30 m
python rain/extract_pardig.py                        # Korean calendar days (ERA5 arm)
python rain/extract_pardig.py --day-convention utc --out results/features/pardig_utc_daily.npz
python rain/extract_era5.py                          # about 18 min, anonymous
python rain/extract_imerg.py --product final         # about 36 min
python rain/extract_imerg.py --product early
python rain/extract_forecast.py --source fgn         # forecast arm, see below
for t in pardig pardig_utc imerg_final imerg_early era5; do
  python rain/build_window_features.py --daily results/features/${t}_daily.npz \
    --labels labels/raw/kfs_15125006.parquet --tag $t
done
```

The repo also has a short forecast arm that the post leaves out: inside each storm, does a
forecast made one to three days ahead (WeatherNext 2, ECMWF ENS, both from the public
WeatherBench2 archive) rank the landslide cells as well as the observed rain? It is a backtest
only; the numbers are in [docs/results.md](docs/results.md#three-days-ahead-one-storm-e9-e9b).

## Development

```bash
uv pip install -r requirements-dev.txt
python -m pytest tests          # the pipeline on a tiny synthetic Korea, about 10 s, no downloads
bash scripts/check_secrets.sh   # credentials, local paths and host names, worktree and history
```

Until the history is rewritten before the repo goes public, `check_secrets.sh` exits non-zero on
its history check (older commits carry local paths and an account ID that the tree no longer
has); a clean worktree check is the part that should pass. It rewrites
`results/secret_scan.json` only when the result changes.

## What's here

Each part of the post, the script that makes it and the file it reads. The run tag is
`cpu-20261217h`; every file under `results/raw/` below is in that folder.

| post section | script | file |
|---|---|---|
| The swap catches more (and the intro) | `eval/run_comparison.py`, `eval/robustness.py` | `imerg_final_all.json`, `robust_imerg_final_all.json` |
| Harder negatives, the same answer | `eval/run_comparison.py`, `eval/robustness.py` | `imerg_{final,early}_{all,rm_era5}.json`, `robust_imerg_*.json` |
| Which storm, not which hillside | `eval/robustness.py` | `robust_imerg_final_all.json` |
| the COOLR probe in that section | `spikes/p6_discrimination.py` (reads `spikes/p3_terrain.py`'s output) | `results/probe/p6_discrimination.json` |
| 5,118 records, 24 storms | `labels/*.py`, `rain/build_window_features.py` | `results/labels_summary/`, `results/features/windows_*_meta.json` |
| figures | `figures/make_figures.py` | `docs/figures/` |
| cover | `figures/cover.py` | `docs/figures/cover/cover-b.png` |

`scripts/run_all.sh` runs every evaluation and `eval/write_results.py` turns the run folder into
[docs/results.md](docs/results.md). The two probes need `requirements-probe.txt`.

## Layout

```
labels/    load, geocode and check the landslide records
rain/      extract each rainfall product over Korea, build per-window features
static/    terrain from Copernicus DEM GLO-30
eval/      the comparison, robustness checks, forecast arm, docs/results.md writer
figures/   every figure and the cover, from results/ only
results/   committed inputs (features/), the headline run (raw/<tag>/), the COOLR probe, env.tsv, runs.tsv
spikes/    the two probes behind the COOLR figure
tests/     the CPU pipeline test on synthetic data
docs/      results and known issues
archive/   research-post/: brief, plan, review ledger, reviews and journal, kept to update the post
```

## Known issues

See [docs/known_issues.md](docs/known_issues.md): 24 storms is the real sample size, the labels
are damage records at village centres, undeclared storms count as negatives, and three of the
five label years fall inside PARDIG's training period.

## Acknowledgments

Built on PARDIG from Google DeepMind, GPM IMERG and the LHASA rule from NASA, ERA5 from
Copernicus and ECMWF, and the WeatherBench2 archive. This is an independent test, not a
validation by any of their authors.

## References

- [The blog post](https://bzantium.github.io/posts/korea-landslide-hazard/)
- [PARDIG paper](https://arxiv.org/abs/2611.13941) (Shalev et al., 2026); the dataset is CC BY 4.0
- [LHASA v1](https://doi.org/10.1002/2017EF000715) (Kirschbaum and Stanley, 2018) and
  [LHASA v2](https://doi.org/10.3389/feart.2021.640043) (Stanley et al., 2021);
  [nasa/LHASA](https://github.com/nasa/LHASA)
- [Stanley et al., 2025](https://doi.org/10.1175/JAMC-D-25-0021.1), LHASA retrained on IMERG V7
- [plotkit](https://github.com/bzantium/plotkit) for the figures; scikit-learn, xarray, pandas

Data used, none of it redistributed except the derived feature files in `results/features/`:

| source | licence |
|---|---|
| PARDIG (Google DeepMind) | CC BY 4.0, anonymous read from GCS |
| GPM IMERG V07 Early and Final (NASA) | free and open, Earthdata login |
| ERA5 (Copernicus, ECMWF) | free and open |
| WeatherNext 2 forecasts (WeatherBench2) | CC BY 4.0 |
| ECMWF ENS forecasts (WeatherBench2) | TIGGE terms, research and education only |
| Copernicus DEM GLO-30 | free and open, attribution |
| Landslide damage records (산림청, data.go.kr 15125006) | KOGL type 3, not redistributed; only counts (`results/labels_summary/`) and window-level totals are committed |
| 리 place nodes (OpenStreetMap) | ODbL 1.0 |
| 읍면동 boundaries (통계청 SGIS 2018) | KOGL type 1 |
| COOLR landslide points (NASA) | open, used in one probe figure |

## License

Code under the MIT License (see [LICENSE](LICENSE)). The data above keep their own licences.
