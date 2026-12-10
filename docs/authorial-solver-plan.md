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

The authored solver compares positional construction with a seeded reverse-search pass. Positional synthesis evaluates binary, signed-binary, windowed, and Horner encodings using bases 4, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64, and 128. A complete selective-radix run through base 16 generated and replay-validated all 1,000 scored programs for **368,703 instructions**; the earlier decimal-only run scored 435,542. On the first 20 scored puzzles, the depth-2/width-16 reverse pass with 16 reusable constants scored 7,127 instructions with radices through 128, versus 8,367 when capped at base 16. A full-set run with base 128 is in progress and has no final score yet.

The depth-2/width-16 configuration with 16 constants and radices capped at 16 generated and validated all 200 practice puzzles for **75,841 instructions**, compared with 164,089 for the previous authorial version. The initial base-128 full-set run exposed a register-pressure edge case at scored puzzle 168. The allocator now prioritizes preserving reserved construction operands, and a regression test reproduces the puzzle. Full-set generation is resuming from a checkpoint whose 150 programs passed replay. Until the resumed run completes validation, the best verified authorial scored-set result is 368,703. The strict 124,842 objective remains unmet, and further progress requires a more effective shared synthesis method than the current per-target construction and bounded reverse search.
