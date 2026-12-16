# Authorial Live-Range Scheduler Experiment

## Goal

The value-DAG compactor previously tried two operation schedules: the order
produced by the selected dependency traversal and one deterministic greedy
pressure order. This experiment adds an opt-in beam that explores additional
legal topological schedules. The aim is to find an order whose live values fit
the 48-register machine and allow the DAG to compile to fewer instructions.

## Method

The beam starts with all retained starting-value nodes emitted. At each depth,
it expands ready operations whose dependencies have already been emitted. It
ranks prefixes by peak live-value count seen so far, current live-value count,
and then lexicographic node order. This makes the search deterministic. The
beam width bounds retained prefixes, while `schedule_layer_state_limit` bounds
the number of successor states generated at any one depth. The per-depth bound
supports deep arithmetic DAGs without imposing a total depth cap.

Each completed order is passed through the existing register allocator. The
result is replayed with the puzzle simulator before it can replace the current
incumbent. Beam search is disabled by default; `schedule_beam_width=0` preserves
the original two-order behavior. The pilot CLI exposes the same option through
`--schedule-beam-width` and `--schedule-layer-state-limit`.

## Verification

Unit coverage checks that the beam returns multiple deterministic legal orders
on a branching DAG, respects width and per-layer bounds, prioritizes a minimum
peak-live order, and compiles/replays the DAG under the puzzle's register
constraints. A candidate-graph test exercises the public opt-in API.

## Bounded pilot

The initial frozen sample contained the ten highest-cost puzzles from the
validated 229,062-instruction authorial baseline. Seven puzzle jobs completed
and checkpointed before the run was stopped while the eighth case exceeded the
runtime budget. The checkpoint CSV retained unchanged baseline programs for
unprocessed rows and validated across all 1,000 puzzles at 229,054. The two
improvements were:

| Puzzle | Baseline instructions | Beam candidate |
| --- | ---: | ---: |
| `scored_0069` | 534 | 529 |
| `scored_0321` | 526 | 523 |

Both wins were reproduced in a clean two-puzzle run with beam width 8, per-depth
successor limit 256, one worker, and two additional locally generated
authorial candidate CSVs as graph inputs. That full 1,000-puzzle candidate also
validated at 229,054 instructions, reducing the total by 8. The same two
puzzles and sources with beam width zero remained at 229,062, isolating the
8-instruction gain from schedule search. The clean beam reproduction took 89.65
seconds; the no-beam comparison took 2.36 seconds. Candidate programs were
synthesized from local candidate graphs; no public program rows or code were
used.

## Reproduction

From the repository root, with the two locally generated source CSVs available
under `artifacts/`:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_authorial_candidate_graph_pilot.py `
  --baseline artifacts/authorial-graph-union-costweighted-complementarity-seed20261309.csv `
  --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv `
  --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv `
  --output artifacts/authorial-live-range-scheduler-winners-reproduction.csv `
  --include-id scored_0069 --include-id scored_0321 `
  --workers 1 --producer-search-limit 1 `
  --schedule-beam-width 8 --schedule-layer-state-limit 256
python -m santa_elf validate data/puzzles.csv `
  artifacts/authorial-live-range-scheduler-winners-reproduction.csv
```
