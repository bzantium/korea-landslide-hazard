# Known issues

What this study cannot tell you, and where each limit shows up in [results.md](results.md).

- **24 storm windows is the real sample size**, not 5,118 records or 226,728 cell-windows. Two
  windows (July 2024 and July 2025) carry 3,548 of the records. Every interval is a bootstrap over
  windows and they are wide. Leaving any one window out, or dealing the folds with five other
  seeds, keeps every primary gain above zero (results.md, "One storm left out").
- **The labels are damage records at village centres**, not a landslide inventory. They lean
  towards places with people and roads, and a record placed at its 리 centre (median error
  1.38 km) can fall in the neighbouring 9 km cell, which is exactly what the in-block ranking
  compares it against. That costs both products alike.
- **Only declared disasters are labelled.** A storm that broke slopes without a declaration is a
  negative here; two negative blocks reach a 99th-percentile daily rain of 202 mm (2022-06-25)
  and 155 mm (2024-08-20). Every detection number is a lower bound, which is why the
  rain-matched negative set is reported next to the full one.
- **Much of the pooled detection is picking the storm, not the cell.** A score that knows only how
  wet a window was Korea-wide reaches 0.335 at a 2% budget. Read the in-window and in-block rows
  for the cell question.
- **PARDIG's model was trained on GPM CORRA rain through 2023**, three of the five label years.
  The temporal view (train to 2023, test on the ten 2024-2025 windows) still favours PARDIG, but
  only its PR-AUC gain clears zero.
- **No comparison with Korean rain gauges.** PARDIG's precipitation skill numbers are over Japan
  against JMA radar; nothing here measures PARDIG's accuracy over Korea.
- **IMERG Early is missing 75 days of 2016-2025**, one of them (2023-07-18) inside the 2023-07-09 to 07-19
  window. Missing days are handled the same way for every product (results.md, "Which IMERG").
- **The comparison uses the four features every product has.** IMERG and ERA5 are read as daily
  products, so PARDIG's 15-minute peaks are not used in the swap.
- **The forecast arm is a backtest only.** WeatherNext's real-time terms exclude Korea, and
  nothing here is or could be a running warning system. ECMWF ENS data are research and
  education use only (TIGGE terms).
- **A cell is about 9 km across**, so this asks "which cell, which storm", never "which hillside".
  `docs/figures/nearby-problem.png` shows how far rainfall gets on the neighbour question with
  NASA COOLR's mapped points for one day.
