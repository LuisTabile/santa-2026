# Authorial Live-Range Scheduler Continuation

## Objective and sample selection

This continuation starts from the validated 229,054-instruction authorial
candidate and tests whether a wider topological-order beam improves additional
high-pressure arithmetic DAGs. A quick profile combined that candidate with
two local authorial source portfolios, selected the default producer DAG for
each puzzle, then measured the peak number of simultaneously live DAG values
under the existing greedy pressure schedule.

To avoid overlap with the previous experiment and its unidentified stopped
case, the entire prior top-10 cost slice was excluded. The frozen two-puzzle
sample was selected by descending profiled peak live values outside that slice:

| Puzzle | Baseline program length | DAG operations | Greedy peak live values |
| --- | ---: | ---: | ---: |
| `scored_0150` | 253 | 253 | 69 |
| `scored_0273` | 287 | 287 | 68 |

The sample did not include the prior winners `scored_0069` and `scored_0321`,
nor any puzzle from the earlier top-10 slice.

## Paired configuration results

Both settings used one worker, producer search limit 1, the same baseline and
two local authorial source CSVs, and wrote a full retained-baseline checkpoint
after each puzzle. Each completed candidate passed exact replay validation for
all 1,000 programs.

| Beam width | Per-layer state limit | `scored_0150` | `scored_0273` | Full total | Runtime |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 64 | 253 → 253 | 287 → 276 | 229,043 (−11) | 33.70 s |
| 8 | 256 | 253 → 253 | 287 → 276 | 229,043 (−11) | 78.06 s |
| 0 (control) | 256 | 253 → 253 | 287 → 287 | 229,054 (0) | 3.31 s |

The lower-width configuration matched the wider one on this sample while
finishing substantially sooner. A clean width-4 rerun on only `scored_0273`
reproduced 287 → 276 in 32.34 seconds and validated at 229,043 across all
1,000 rows. This is a sample result; it does not establish the same savings on
the full scored set. No public program rows or code were used.

## Input provenance

The local source inputs used in both paired runs had these SHA-256 digests:

| Input | SHA-256 |
| --- | --- |
| `authorial-live-range-scheduler-229054.csv` | `a461a0793ac47908e44ac8b1004e61590b46be62b402a506bb0536892f62baa5` |
| `authorial-graph-union-alllocal-full-20261290.csv` | `5fe967f4287b55e81c57ab262ddda4b185dc7c94f35aa3c7986e2f63330d3126` |
| `authorial-graph-milp-rewrite-full-seed20261274.csv` | `d5c72278a2c85330753ceace5d83493640a02c4685e8a31f265a92cdbdf74749` |

The generated CSV files remain local under ignored `artifacts/`.

## Reproduction

Run from the repository root with the three input files above available in
`artifacts/`:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_authorial_candidate_graph_pilot.py `
  --baseline artifacts/authorial-live-range-scheduler-229054.csv `
  --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv `
  --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv `
  --output artifacts/authorial-live-range-continuation-width4.csv `
  --include-id scored_0150 --include-id scored_0273 `
  --workers 1 --producer-search-limit 1 `
  --schedule-beam-width 4 --schedule-layer-state-limit 64
python -m santa_elf validate data/puzzles.csv `
  artifacts/authorial-live-range-continuation-width4.csv
```
