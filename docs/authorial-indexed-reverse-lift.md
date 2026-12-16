# Indexed Reverse Lift Search: Neutral Pilot

## Hypothesis

The native reverse search evaluates quotient lifts of the form `q * factor + remainder` and `q * factor - remainder`. Its original loop scans every factor/remainder pair for every frontier state, even though divisibility is determined by the remainder class modulo the factor. Indexing remainder anchors by residue may reduce search overhead enough to explore more useful reverse paths under the same configured expansion budget.

## Prototype

The temporary Rust prototype built a per-factor map from `remainder % factor` to anchor indices. For each frontier state, it looked up the residue classes required by addition and subtraction, then passed matching predecessors through the existing path-cost, DAG compilation, register-allocation, and replay gates. A differential Rust test compared the indexed pairs with exhaustive factor/remainder enumeration over several values and found exact equality. All seven native tests passed.

## Results

The validated authorial baseline was 229,041 instructions.

- A matched low-budget run on `scored_0744` (16 beam width, depth 6, 64 seeds, 128 anchors, 64 lift anchors, 5,000 expansions, puzzle beam 2) found no complete paths and no score change. The indexed prototype took 1.23 seconds; the unmodified main-branch control took 0.90 seconds with the same output.
- A width-one run on `scored_0744` (16 beam width, depth 6, 64 seeds, 128 anchors, 64 lift anchors, 100,000 expansions, puzzle beam 1) completed in 3.23 seconds. The generated program was 770 instructions, 228 longer than the 542-instruction incumbent, so the runner retained the incumbent.
- A larger three-puzzle run (96 beam width, depth 8, 160 seeds, 256 anchors, 300,000 expansions, puzzle beam 4) found multiple complete paths on several early targets, where the previous search found none. It timed out at 90 seconds per puzzle before finishing any of the three programs. Truncated outputs did not validate and were discarded.

The branch therefore produced no strict improvement over 229,041. Its low-budget throughput was slower, and its larger-budget path growth caused timeouts. The prototype was removed instead of integrated. The result shows that reducing pair checks alone does not solve the candidate-quality and state-growth bottlenecks.

No public solution rows or code were used. The full incumbent remains locally replay-validated across 1,000 puzzles.
