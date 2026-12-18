# Design review D1, 2026-12-17

## How it was run

The Workflow tool is not available in this session, so `workflows/review.js` could not be executed.
Per the skill's fallback, the four `design` lenses from that script (`showcase`, `feasibility`,
`security`, `scope`) were run as independent subagents with the script's own prompts, severity scale
and kind list, each told not to edit files and limited to the repo plus the "Safe checks" commands.
Twenty findings came back, five per lens; merged, none were duplicates across lenses (the scope lens
and the feasibility lens overlapped on `B4` but as different kinds, which the script says to keep
separate).

## Verification

Skeptic subagents were not run. Instead every high and medium finding was checked directly, which
for this stage was possible because all twenty rest on files in this repo or on a measurable fact:

- **Checked against the files by reading them** (D1-1 through D1-10, D1-13 through D1-19): each cites
  a line in `docs/brief.md`, `docs/design.md`, `docs/blockers.md` or `.gitignore` that says what the
  finding says it says. The key-in-query-string claim (D1-1) is confirmed by our own
  `results/probe/p7_label_api.json`; the COOLR single-event claim (D1-2) by
  `results/probe/p5_coolr.json`; the baseline feature mismatch (D1-14, D1-15) by the booster's
  feature list in `docs/notes.md`.
- **Checked by running a new probe** (D1-11, D1-12, D1-20): three findings asserted that something
  unmeasured would not work. Rather than argue, they were measured. P9 confirmed the live-store
  finding and quantified it (73 min for a 30-day re-read against S5's 60-min bound). P10 refuted the
  implicit premise that beat 2 must depend on an Earthdata account, by finding and verifying a
  no-account comparator. P11 partly refuted the terrain-cost finding (the stack is 4.2 minutes, not a
  problem) while confirming its TWI half (no seam-handling library is available).
- **Nothing was dropped as unreal.** One finding (D1-20) was downgraded in substance by measurement:
  the cost concern was wrong, the library concern was right, and the ledger records both.

Because skeptics did not run, every verdict here is the session's own, which is weaker than the
script's design. This is stated at Gate A.

## Findings by lens

- `showcase`: D1-6 (IMERG is the unprobed half of the pitch, high, story), D1-7 (criteria in a
  retired metric, high, docs), D1-8 (out-of-season opening, medium, story), D1-9 (S1's slope clause
  has no rung, medium, feature), D1-10 (the protocol outgrew the demo, medium, scope).
- `feasibility`: D1-11 (live store unprobed, high, reliability), D1-12 (S3 has no spike or budget,
  high, feature), D1-19 (the 7-day clock cannot fit the calendar, medium, reliability), D1-20 (30 m
  terrain and TWI unprobed, medium, reliability), D1-15 (`B4` needs `gwetprof`, medium, feature).
- `security`: D1-1 (key in the query string reaches tracked files, high), D1-2 (beat 3 against
  KOGL-3, high), D1-3 (`.netrc` underspecified, medium), D1-4 (S7's scan has no owner, medium),
  D1-5 (the pitch's no-account claim, medium, story).
- `scope`: D1-13 (M3 is most of the spend, high), D1-14 (five baselines, two unrunnable, high),
  D1-16 (cloud surface for a tailnet page, medium), D1-17 (the evaluation matrix, medium), D1-18
  (unprobed static layers, medium).

All twenty are in `docs/ledger.md` with their actions; all twenty were acted on in this round, so
nothing is carried into Gate A as open. Three new probes (P9, P10, P11) and one probe fix
(`p1_access.py` now records chunk shapes) came out of the review.
