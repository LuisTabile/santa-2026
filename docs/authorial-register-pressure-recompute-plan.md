# Register-Pressure Schedule and Rematerialization Plan

## Objective

Recover shorter authorial value DAGs that are rejected only because the current compiler cannot schedule their live values into the puzzle's 48 registers. A valid retained-baseline candidate must remain strictly shorter and pass exact replay.

## Evidence and source scope

A deterministic census reconstructed one producer graph per scored puzzle from three local authorial artifacts: the 229,041-instruction checkpoint, the all-local graph-union source, and the local MILP-rewrite source. The default pressure order exceeded 48 live DAG values on 470 puzzles; schedule compilation failed on 472. Thirteen selected graphs had fewer operation nodes than the shortest source program, for 83 instructions of theoretical saving before register allocation. These are graph-node lower bounds, not realized score gains.

The 13 opportunities are `scored_0446`, `scored_0075`, `scored_0370`, `scored_0865`, `scored_0123`, `scored_0527`, `scored_0771`, `scored_0636`, `scored_0493`, `scored_0036`, `scored_0848`, `scored_0306`, and `scored_0655`.

## Plan

1. Freeze and exact-validate the three local authorial source CSVs and scored puzzle data.
2. Run a matched opportunity-ranked pilot with the existing bounded topological schedule beam. The sample is fixed to the 13 DAGs whose selected graph is strictly smaller than every source program.
3. If bounded scheduling yields gains, run a second matched pass over the same 13 cases using MILP producer selection, local internal rewrites, and two-step target recipes while retaining the schedule beam.
4. Only if shorter DAGs remain unallocatable after the stronger producer pass, prototype bounded rematerialization: split selected high-fanout producer uses by cloning a value node near a subset of consumers, then reschedule and compile. A clone is retained only if it reduces peak live values and the final replay-valid program remains shorter than the local incumbent.
5. Add deterministic unit fixtures for any rematerialization code and its replay behavior. Expand beyond the initial opportunities only if paired runs continue to yield strict net score reductions. Validate the complete retained-baseline artifact before considering a PR.

## Constraints

- Use only the three local authorial candidate artifacts and official puzzle inputs as search data.
- Keep all generated candidates under ignored `artifacts/`; preserve the source checkpoint.
- Do not merge this branch or open a PR for a neutral experiment. A PR is justified only by a material, fully replay-validated reduction.

## Stop conditions

Stop if schedule search and bounded rematerialization cannot compile a DAG under the 48-register limit, if the recomputation overhead consumes all operation savings, or if a candidate fails exact replay.

## First matched pilot

The existing schedule beam was run at width 4 with 64 states per layer on all 13 frozen cases. It shortened eight programs and saved 48 instructions in total: `scored_0075` (10), `scored_0123` (8), `scored_0306` (2), `scored_0370` (9), `scored_0527` (7), `scored_0655` (1), `scored_0848` (3), and `scored_0865` (8). The five other programs were retained unchanged. The full 1,000-row candidate validated at **228,993**, with no regressions. This recovers 48 of the 83 graph-node savings estimated by the read-only census; it is a local result, not a Kaggle submission score. No rematerialization code was needed for this pilot.

Reproduce from the repository root, with the three local authorial source CSVs present, by running:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-live-range-scheduler-229041.csv --output artifacts/authorial-pressure-schedule-width4.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --strategy greedy --schedule-beam-width 4 --schedule-layer-state-limit 64 --producer-search-limit 4 --workers 4 --include-id scored_0446 --include-id scored_0075 --include-id scored_0370 --include-id scored_0865 --include-id scored_0123 --include-id scored_0527 --include-id scored_0771 --include-id scored_0636 --include-id scored_0493 --include-id scored_0036 --include-id scored_0848 --include-id scored_0306 --include-id scored_0655
python -m santa_elf validate data/puzzles.csv artifacts/authorial-pressure-schedule-width4.csv
```

## MILP follow-up probe

A follow-up on the same fixed 13-case sample combined MILP producer selection, two producer-order restarts, two rewrite rounds, internal rewrites, two-step target recipes, and the same schedule beam. It was stopped after more than seven minutes without completing a puzzle. The retained output remained the already validated 228,993 checkpoint; the incomplete run produced no candidate change and no score claim. This indicates that the full MILP/rewrite combination is too expensive for the 13-case follow-up as configured. The next experiment should use a cheap structural prescreen to rank alternate producer mutations before invoking schedule compilation.

## One-mutation opportunity census

A deterministic read-only census tried each of the first four alternate producers for one retained node at a time, then counted retained DAG operations without attempting register compilation. Across all 1,000 scored puzzles, 32 had at least one single-node producer mutation whose DAG was shorter than the current 228,993 incumbent. There were 49 such alternatives, and the best single mutation per puzzle represented 533 theoretical saved instructions before register pressure and exact replay.

The next frozen schedule-beam sample is the 16 highest-potential puzzles: `scored_0182`, `scored_0413`, `scored_0384`, `scored_0936`, `scored_0206`, `scored_0484`, `scored_0408`, `scored_0275`, `scored_0505`, `scored_0351`, `scored_0407`, `scored_0935`, `scored_0534`, `scored_0420`, `scored_0517`, and `scored_0860`. Potential savings are DAG-node counts, not realized score claims.

## Ranked schedule-beam results

The width-4 schedule beam with 64 states per layer ran on the 16 frozen cases, starting from the 228,993 validated candidate. All 16 programs improved; the combined reduction was 509 instructions. The new fully validated 1,000-program candidate totals **228,484**. The per-puzzle savings were: `scored_0182` (49), `scored_0413` (46), `scored_0384` (41), `scored_0936` (37), `scored_0206` (36), `scored_0484` (37), `scored_0408` (33), `scored_0275` (29), `scored_0505` (29), `scored_0351` (26), `scored_0407` (27), `scored_0935` (29), `scored_0534` (20), `scored_0420` (18), `scored_0517` (38), and `scored_0860` (14). Exact validation passed for all 1,000 rows.

The remaining untested cases in the 32-puzzle census are `scored_0791`, `scored_0154`, `scored_0099`, `scored_0415`, `scored_0643`, `scored_0826`, `scored_0640`, `scored_0265`, `scored_0506`, `scored_0894`, `scored_0245`, and `scored_0395`. They form the final planned band for this opportunity family.

Reproduce the ranked 16-case run with:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-pressure-schedule-width4.csv --output artifacts/authorial-pressure-ranked-width4.csv --alternate artifacts/authorial-live-range-scheduler-229041.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --strategy greedy --schedule-beam-width 4 --schedule-layer-state-limit 64 --producer-search-limit 4 --workers 4 --include-id scored_0182 --include-id scored_0413 --include-id scored_0384 --include-id scored_0936 --include-id scored_0206 --include-id scored_0484 --include-id scored_0408 --include-id scored_0275 --include-id scored_0505 --include-id scored_0351 --include-id scored_0407 --include-id scored_0935 --include-id scored_0534 --include-id scored_0420 --include-id scored_0517 --include-id scored_0860
python -m santa_elf validate data/puzzles.csv artifacts/authorial-pressure-ranked-width4.csv
```

## Final census band

The width-4 schedule beam then evaluated the remaining 12 IDs from the one-mutation census. All 12 programs improved, saving 59 instructions: `scored_0245` (1), `scored_0395` (1), `scored_0099` (4), `scored_0265` (1), `scored_0506` (1), `scored_0415` (1), `scored_0154` (34), `scored_0791` (11), `scored_0640` (1), `scored_0826` (1), `scored_0894` (1), and `scored_0643` (2). The retained-baseline artifact passed exact validation on all 1,000 scored puzzles at **228,425** (SHA-256 `432368070d312e1a5ffe80e9291601147914a58fa384227bb089292b1c3259d9`). Across all 41 evaluations in the initial and opportunity-ranked bands, the full validated candidate improved by 616 over 229,041. No public solution rows were used, and no Kaggle submission score is claimed.

Reproduce the final band with:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-pressure-ranked-width4.csv --output artifacts/authorial-pressure-finalband-width4.csv --alternate artifacts/authorial-live-range-scheduler-229041.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --strategy greedy --schedule-beam-width 4 --schedule-layer-state-limit 64 --producer-search-limit 4 --workers 4 --include-id scored_0791 --include-id scored_0154 --include-id scored_0099 --include-id scored_0415 --include-id scored_0643 --include-id scored_0826 --include-id scored_0640 --include-id scored_0265 --include-id scored_0506 --include-id scored_0894 --include-id scored_0245 --include-id scored_0395
python -m santa_elf validate data/puzzles.csv artifacts/authorial-pressure-finalband-width4.csv
```

The repository test suite passed all 147 tests after this experiment. `python -m compileall -q src scripts` also completed successfully. The next potential step is a cheaper screening strategy for additional producer-mutation DAGs; the MILP/rewrite combination tested here was stopped for runtime before completing a puzzle.
