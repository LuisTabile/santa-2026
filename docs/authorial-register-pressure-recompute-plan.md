# Register-Pressure Rematerialization Plan

## Objective

Recover shorter authorial value DAGs that are rejected only because the current compiler cannot schedule their live values into the puzzle's 48 registers. A valid retained-baseline candidate must remain strictly shorter and pass exact replay.

## Evidence and source scope

A deterministic census reconstructed one producer graph per scored puzzle from three local authorial artifacts: the 229,041-instruction checkpoint, the all-local graph-union source, and the local MILP-rewrite source. The default pressure order exceeded 48 live DAG values on 470 puzzles; schedule compilation failed on 472. Thirteen selected graphs had fewer operation nodes than the shortest source program, for 83 instructions of theoretical saving before register allocation. These are graph-node lower bounds, not realized score gains.

The 13 opportunities are `scored_0446`, `scored_0075`, `scored_0370`, `scored_0865`, `scored_0123`, `scored_0527`, `scored_0771`, `scored_0636`, `scored_0493`, `scored_0036`, `scored_0848`, `scored_0306`, and `scored_0655`.

## Plan

1. Freeze and exact-validate the three local authorial source CSVs and scored puzzle data.
2. Run a matched opportunity-ranked pilot with the existing bounded topological schedule beam. The sample is fixed to the 13 DAGs whose selected graph is strictly smaller than every source program.
3. For any remaining unallocatable DAG, prototype bounded rematerialization: split selected high-fanout producer uses by cloning a value node near a subset of consumers, then reschedule and compile. A clone is retained only if it reduces peak live values and the final replay-valid program remains shorter than the local incumbent.
4. Add deterministic unit fixtures for pressure reduction, clone limits, dependency correctness, and replay. Compare the cloned candidate against the unmodified compiler on the same graph.
5. Expand beyond these 13 only if the pilot yields a strict net score reduction. Validate the complete retained-baseline artifact before considering a PR.

## Constraints

- Use only the three local authorial candidate artifacts and official puzzle inputs as search data.
- Keep all generated candidates under ignored `artifacts/`; preserve the source checkpoint.
- Do not merge this branch or open a PR for a neutral experiment. A PR is justified only by a material, fully replay-validated reduction.

## Stop conditions

Stop if schedule search and bounded rematerialization cannot compile a DAG under the 48-register limit, if the recomputation overhead consumes all operation savings, or if a candidate fails exact replay.
