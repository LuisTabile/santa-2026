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

## Evaluated experiment: seed reusable expression factors

The shared-expression-factor experiment inspected the bounded expression DAG generated from puzzle starting values and seeded non-target values dividing multiple targets. On 200 practice puzzles it produced 55,795 instructions, but this is not a clean ablation against the older 75,841 baseline because the solver settings differ. A scored pilot with the uncorrected rough-cost prefilter improved only seven instructions on the first 12 puzzles and frequently generated longer candidates; it was stopped. The prefilter was then removed in favor of cached exact encoding-cost estimates, and focused unit tests passed. A six-puzzle benchmark with the corrected ranking exceeded the practical runtime budget and was stopped before producing a result. Therefore this experiment is not promoted as a scored improvement. Its main finding is that factor estimates must account for the solver's real encoding costs and already reusable values, and evaluation must control for solver configuration.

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

### Expression-factor offsets

The factor search now has an optional extension for constructions of the form `factor_expression * quotient + offset` and `factor_expression * quotient - offset`, where the factor is a locally generated expression and the offset is a value already held in a register. A synthetic regression test covers both signs. In a controlled six-puzzle pilot on the hardest scored cases, the offset-enabled candidates reduced the incumbent sample total from 3,250 to 3,230 instructions, improving three puzzles by 20 instructions total; the feature-off candidates did not improve that incumbent sample. A four-puzzle practice pilot also improved the selected total by 10 instructions over the feature-off variant. These are pilot measurements, not a full scored result. The full 1,000-puzzle, checkpointed evaluation is implemented in `scripts/run_expression_factor_offsets_scored.py`; it retains the incumbent whenever a candidate is longer and replays every accepted program.

The latest authorial candidate uses deterministic Miller–Rabin primality checks and Pollard rho to find exact divisors beyond the integer catalog through 257, and expands signed and unsigned positional radices through base 256, with additional bases 320, 384, 512, and 1,024. Against the 270,788-instruction base-128 candidate, the full run improved the composed output to **268,704**. A hard-target-first pass with starting-value radices then reduced the total to **266,290** across all 1,000 puzzles, saving 2,414 instructions over the 268,704 incumbent. This pass used reverse depth 2, beam width 16, expression factor search, future-value preservation, shallow construction, at most eight seeds, shared factor limit 2, and greedy-cone dead-code elimination. A bounded reverse-expression-anchor search (depth 3, beam width 32, expression cost 2) shortened `scored_0297` from 207 to 200 instructions. Retaining that result only when shorter produced a fully replay-validated 1,000-row authorial CSV at **266,283**, with no per-puzzle regressions. No public solution rows were used. The current candidate remains 141,441 above the 124,842 reference and has not been submitted to Kaggle. Wider/deeper reverse searches were not promoted: depth 4 did not improve this puzzle, and a depth-5 full sweep produced no completed puzzle during the measured run. The shared-expression-factor experiment and its limitations are documented above. Reproduce the latest result with `python scripts/run_reverse_anchor_sample.py`; the script replays all 1,000 programs before reporting the total. The remaining gap is large, so further work should prioritize a materially different shared-intermediate/DAG search instead of small parameter changes.

To reproduce the 268,704-instruction radix candidate, place the scored puzzle CSV at `data/puzzles.csv` and the validated 270,788-instruction candidate at `artifacts/authorial-synthesis-radices-128.csv`. Run `python scripts/run_radix_bases_256.py`, then validate `artifacts/authorial-synthesis-radices-256.csv`. To reproduce the 266,290 baseline, keep that file at `artifacts/authorial-synthesis-radices-256.csv`, run `python scripts/run_hard_target_schedule.py`, and validate `artifacts/authorial-synthesis-hard-target-schedule.csv`. To reproduce the latest 266,283 candidate, keep the 266,290 file as the baseline and run `python scripts/run_reverse_anchor_sample.py`; the output is `artifacts/authorial-synthesis-reverse-anchor-sample.csv`. Generated artifacts are excluded from Git.

Earlier authorial results include the dense-radix reduction from 280,580 to 278,630 and subsequent dead-code elimination to 278,236; a seed-40 shared-factor pass reduced that to 277,691; easy-first target ordering reached 277,478; future-use-aware register retention reached 276,942; and dynamic target scheduling with 40, 16, and 8 constants reached 276,725, 275,314, and 274,642 respectively. On an 80-puzzle benchmark, future-retention saved 136 instructions (30 wins). The 8-constant dynamic schedule saved 27 over the 16-constant incumbent on a deterministic 40-puzzle sample (6 wins), then saved 672 across all 1,000 puzzles. Earlier experiments include a 2,344-instruction reduction below the 280,580 wide-radix result, a 1,261-instruction improvement from 280,580 to 279,319, and balanced signed-radix improving the earlier 317,754 base-128 result by 22,704. Across a 20-puzzle sample, easy-first scheduling saved 21 instructions, hard-first saved six, and ascending or descending numeric order saved none. Reverse-search depth 3 saved eight instructions on an 80-puzzle sample; depth 4 saved none on 12 hard/representative puzzles. Expanding the live-expression dictionary from one to two operations saved five instructions on 20 puzzles. Wider signed windows 3–14 reduced a 40-puzzle sample by only five instructions. These experiments and the modest shared-cone gain do not approach the strict objective. No public solution rows were used to create this authorial candidate.

The depth-2/width-16 configuration with 16 constants and radices capped at 16 generated and validated all 200 practice puzzles for **75,841 instructions**, compared with 164,089 for the previous authorial version. A register-pressure edge case at scored puzzle 168 has a regression test and allocator fix. The next search direction is to retain useful prior targets as factors or offsets for remaining targets, building on the measured gains from adaptive radix synthesis.
