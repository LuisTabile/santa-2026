# Window repair continuation: cap 200

## Objective

Test whether the successful adjacent-pair rewrite pass still leaves useful
reductions after the 50 accepted-rewrite-per-puzzle cap. Start from the current
best validated authorial candidate at 227,828 instructions. This remains a
bounded experiment toward the strict <124,842 objective; it does not redefine
completion.

## Evidence and hypothesis

The prior pairwise window sweep started at 228,311 and saved 424 instructions
with a cap of 10 accepted rewrites per puzzle. A continuation raised the cap to
50 and saved another 59, yielding a validated 227,828 candidate. This is direct
evidence that the earlier cap concealed additional locally removable work. The
next measured question is whether the cap of 50 itself stopped further useful
rewrites.

## Frozen inputs

- Official scored puzzles: the existing local `data/puzzles.csv`.
- Baseline: `artifacts/authorial-window-repair-continuation.csv`.
- Baseline SHA-256: `4172CB5E2B523A902AEC793C71C987DB82F0B193955CE31A718102ACD91F9B41`.
- Baseline exact-replay score: 227,828 across 1,000 puzzles.
- Search data: only the official puzzles and this authorial incumbent.

## Experiment

Run the existing deterministic adjacent-pair repair implementation across all
1,000 puzzles, restarting a puzzle after each accepted strict shortening, with
`max_window=2`, `window_budget=10,000`, `max_states=4,000`, and
`max_rewrites=200`. Keep a complete fallback-preserving CSV. The runner's full
simulator validation must succeed before comparing scores.

If the run saves at least 25 instructions across at least two puzzles, record
the gain and consider a separate higher-cap continuation. If it saves less,
document the plateau and stop this operator. Any candidate remains local until
the method yields a meaningful measured change; no PR or merge is planned for a
neutral result.

## Result

The full run examined 226,828 adjacent instruction pairs over all 1,000
puzzles and accepted zero rewrites. Exact validation confirmed 227,828
instructions. The output SHA-256 exactly matches the baseline
(`4172CB5E2B523A902AEC793C71C987DB82F0B193955CE31A718102ACD91F9B41`). The
50-rewrite continuation had already reached a fixed point for this adjacent-pair
operator; increasing the cap to 200 provides no additional reduction. Stop
this cap-only line and change the repair neighborhood or search representation.

## Reproduction

From the repository root, with the frozen inputs present locally:

```powershell
python scripts/run_window_repair_pilot.py `
  --puzzles data/puzzles.csv `
  --baseline artifacts/authorial-window-repair-continuation.csv `
  --output artifacts/authorial-window-repair-cap200.csv `
  --sample-count 1000 `
  --max-window 2 `
  --window-budget 10000 `
  --max-states 4000 `
  --max-rewrites 200
python -m santa_elf validate data/puzzles.csv `
  artifacts/authorial-window-repair-cap200.csv
```
