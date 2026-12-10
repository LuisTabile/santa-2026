# Authorial Solver Research and Plan

## Objective

Build a deterministic, independently implemented solver for Santa 2026 that produces a complete valid submission below the 124,842-instruction reference. The final candidate must be synthesized by this solver and must not be a row-wise merge of public portfolios. Public material may inform algorithm design and benchmarking, but its program rows are not candidate inputs to the authorial run.

## Competition model

Each puzzle is a bounded straight-line program problem with 48 mutable registers, positive integer values no greater than the puzzle limit, exact `+`, `-`, `*`, `/`, and a requirement to hit every listed target. The objective sums instruction counts across all 1,000 puzzles. The local reference simulator is the source of truth for candidate validity.

## Research findings

- Kaggle's competition description frames the task as short arithmetic programs from small starting values, with an exact total-instruction metric. See [the official competition overview](https://www.kaggle.com/competitions/santa-2026/overview).
- The current deterministic solver encodes each target independently in binary/signed-window form, then tries one-step arithmetic relations and products/offsets with already cached values. It processes targets in ascending numeric order. This is reproducible but can miss useful non-target intermediates and dependencies where a larger target is a useful parent for a smaller target.
- Addition-chain literature supports binary/window constructions as cheap upper bounds and branch-and-bound or bounded search for short chains. See [Efficient Generation of Minimal Length Addition Chains](https://epubs.siam.org/doi/abs/10.1137/S0097539795295663) and [An Efficient Multicore Algorithm for Minimal Length Addition Chains](https://www.mdpi.com/2073-431X/8/1/23). The competition is harder than a classical addition-chain problem because it has multiple starts, four arithmetic operations, bounded intermediate values, register reuse, and a set of targets.
- Recent competition writeups describe value-set exploration, local cone rebuilds, portfolio unions, and solver-driven recombination. This project will implement its own search and synthesis pipeline rather than copy public programs or submit a merged portfolio.
- Recent public Kaggle experiments also report gains from backward frontier search and dictionaries of short expressions. These motivate bounded reverse search and reusable small constants here; this repository does not import their program rows or implementation code. See the [backward frontier rewrite notebook](https://www.kaggle.com/code/avazaku/elf-calc-backward-frontier-rewrite) and the [wider dictionary notebook](https://www.kaggle.com/code/konbu17/santa-2026-wider-dictionary-portfolio-163k).

## Hypotheses to test

1. Target scheduling affects which intermediates survive and how many later targets become one-step constructions; numeric ascending order is not universally best.
2. A bounded shared-value search can discover useful intermediate arithmetic values that are not listed targets, then amortize their cost over multiple targets.
3. Backward residual/factor proposals from unsolved targets can narrow the forward search: for known value `a` and target `t`, consider positive bounded values such as `t-a`, `t+a`, `t/a`, `a/t`, and exact factor quotients where the operation is legal.
4. A multi-start beam or iterated local search can explore target order and value-set choices while retaining the best fully replayable candidate.

## Implementation sequence

1. Freeze and record the 124,842 reference score and hashes locally; keep it only for measuring deltas, never as a row source for the authorial output.
2. Add target-order strategies to the existing solver and compare ascending, descending, even/odd, and outside-in orders on the 200-puzzle practice set. Ascending had the lowest measured total, so it remains the default.
3. Prototype a bounded forward/backward value search and a reusable small-constant basis on practice puzzles. Every accepted instruction must obey the actual register/value rules; every final candidate must pass `simulate`.
4. Benchmark on the complete scored set, recording total score, per-puzzle deltas, runtime, and exact configuration. Use the deterministic solver as fallback for any puzzle where search fails.
5. Iterate only on measured bottlenecks. Full objective success requires a solver-generated 1,000-row CSV with score below 124,842 and a complete local validation pass.

## Acceptance criteria

- The authorial generation command has no portfolio inputs and does not copy candidate rows from public submissions.
- All 1,000 programs pass the local exact simulator and CSV constraints.
- The aggregate instruction count is strictly below 124,842.
- The run can be reproduced from documented code, inputs, and parameters.
- Existing unit tests and new search-specific tests pass.

## Current status

The authored solver currently compares a positional baseline, a shallow expression pass, and a seeded reverse-search pass. On all 200 practice puzzles, the seeded depth-5/width-32 version scored 164,089 instructions versus 192,719 for the earlier authored shallow version (14.8% lower); all 200 programs passed exact replay. On the first 20 scored puzzles, the depth-5/width-32 pass scored 20,401 instructions with no seeded constants, 20,286 with four, 19,453 with eight, and 19,612 with ten. The best of these configurations took 54.6 seconds, versus 3.4 seconds for the positional baseline. For the same 20 puzzles, target ordering by ascending value scored 21,929; descending value 22,477; sparse binary digits first 22,709; dense binary digits first 22,480; and largest magnitude first 22,068. The ascending order remains best among those tested.

A depth-30/width-64 search with ten seeded constants improved the first three scored puzzles from 5,057 positional instructions to 2,704, but took 93.7 seconds. A 20-puzzle run of this deep configuration was stopped after more than two minutes without producing a result. A 200-puzzle run on the practice data was also stopped after several minutes; the CLI currently writes only after the full generation loop, so no partial score was retained. These runs are not evidence of a complete-set score. The previous complete authored CSV scored 928,714, and the strict 124,842 objective has not yet been met. The measured per-puzzle totals remain far above that reference, so further work needs a substantially more efficient shared search rather than simply increasing per-target reverse depth.
