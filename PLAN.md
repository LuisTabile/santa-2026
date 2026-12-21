# Project Plan and Delivery Status

## Objective

Build a reproducible, rule-compliant solver for Kaggle's Santa 2026 — The Elf Calculator competition, validate it against the complete scored dataset, and produce a correctly formatted submission file.

## Competition contract

- Each scored puzzle provides starting values, ordered targets, a value limit, and 48 registers.
- An instruction is `[operator, source_a, source_b, destination]`; operators are `+`, `-`, `*`, and exact `/`.
- Register values must remain positive integers no greater than the puzzle's `value_limit`; subtraction must stay positive and division must have no remainder.
- Every target must appear in a register at least once. Starting values count, and coverage persists after a register is overwritten.
- A program may contain at most 4,096 instructions and its UTF-8 CSV cell may contain at most 131,072 bytes.
- The submission CSV must contain exactly the `id,program` columns and one row for every scored ID. The score is the total instruction count; lower is better.

## Delivered components

1. A Python package with validated puzzle and instruction models, a reference simulator, solver strategies, CSV generation, and a command-line interface.
2. A deterministic heuristic combining direct operations, reusable register values, binary and signed-binary representations, adaptive Horner bases, and factored constructions.
3. An independent validator for all competition arithmetic, coverage, schema, identity, and size requirements.
4. Unit tests for arithmetic edge cases, malformed inputs, register reuse, solver behavior, randomized puzzles, signed-window representations, and CSV round trips.
5. Full-dataset evaluation against Kaggle's sample submission and the 200-puzzle practice set.
6. English-language setup, methodology, and benchmark documentation.
7. A portfolio merger that replays public candidate programs against local puzzles and selects the shortest valid candidate per puzzle.

## Verification evidence

- 100 tests pass with `python -m unittest discover -s tests -q` (latest complete run: 487.994 seconds), including route discovery and signed scaled-difference synthesis.
- The preceding independently generated checkpoint is `artifacts/authorial-native-beam-bounded-seed20261272.csv`: 242,441 instructions across all 1,000 scored puzzles, fully replay-validated and 117,599 above the 124,842 reference. It does not use public solution rows.
- A target-derived scaled-difference pass improved 106 of 1,000 programs by 226 instructions. A wider follow-up then saved two more on 24 sampled programs. The latest candidate `artifacts/authorial-scaled-difference-wide-seed20261275.csv` replay-validates at 242,210 instructions, 117,368 above the reference. The implementation and tests are in `src/santa_elf/target_structure.py` and `tests/test_target_structure.py`; the runner is `scripts/run_scaled_difference_pilot.py`.
- A depth-3, width-32 reverse-anchor regeneration on the five costliest puzzles produced no strict improvements and kept the full validated score at 263,139. See [the authorial search plan](docs/authorial-solver-plan.md).
- A reuse-aware dynamic target schedule produced no gains on a deterministic four-puzzle scored ablation; the best fully validated authorial result remains 263,139. See [the authorial search plan](docs/authorial-solver-plan.md).
- The solver produced and validated programs for all 1,000 scored puzzle IDs.
- The scored programs total 946,817 instructions, 36.5% fewer than the 1,490,379-instruction Kaggle sample.
- The largest scored program has 2,127 instructions and a 30,518-byte program cell, below the competition limits.
- All 200 practice puzzles also pass validation; family-level results are recorded in [the evaluation report](docs/baseline-evaluation.md).
- Kaggle successfully received the windowed signed-digit submission and reported a public score of 946,817, improving on the previous 1,054,594 submission.
- The Apache-2.0 Asterios Panoras portfolio snapshot (version 597, December 4, 2026) merges with the local baseline to 125,213 instructions. All 1,000 resulting programs pass the local reference simulator. Kaggle submission is pending.
- ZhuRunda's CC0 dataset snapshot (version 61, December 9, 2026) improved the earlier portfolio to 124,908 instructions. Ishan Karnick's Apache-2.0 frontier dataset (version 1300) yielded a merged candidate of 124,844 instructions.
- GoodPJW's Apache-2.0 deep-rebuild notebook outputs yielded two further independently replayed one-instruction improvements. The latest merged candidate totals 124,842 across all 1,000 puzzles; Kaggle confirmed the same public score.
- The December 21, 2026 Ishan Karnick v2271 Apache-2.0 frontier merged 335 shorter programs into the 124,842 incumbent, saving 686 instructions. The complete 1,000-row result replay-validated at 124,156 with zero regressions; it is a local candidate and has not been submitted. See [the experiment report](docs/public-frontier-v2271-results.md).
- The current acceptance target is 124,156. The [score-improvement roadmap](docs/score-improvement-roadmap.md) defines fixed public and authorial pilot sets, go/no-go thresholds, instrumentation, and full-replay requirements for all future experiments.
- An independent authorial wide-radix adaptive-basis candidate generated and validated all 1,000 scored programs for 280,580 instructions, improving the prior 282,691 score by 2,111 (0.75%); no public solution rows were used.
- A factor-aware authorial pass selected shorter programs against the validated 280,580 candidate and generated 279,319 instructions. The CLI replay validator confirmed all 1,000 rows; the 1,261-instruction improvement (0.45%) uses no public solution rows. The candidate remains 154,477 above the 124,842 reference and has not been submitted to Kaggle.
- A dense-radix authorial pass tested all bases 2–32 and selected a 278,630-instruction candidate against the 279,319 predecessor. All 1,000 rows passed CLI replay validation; the 689-instruction reduction (0.25%) uses no public solution rows. The candidate remains 153,788 above the 124,842 reference and has not been submitted to Kaggle.
- Dependency-based dead-code elimination reduced the dense-radix candidate to 278,236 instructions. The resulting 1,000-row CSV passed the CLI replay validator; all 40 unit tests pass, including deletion and dependency-preservation cases. The score remains 153,394 above the 124,842 reference.
- A seeded reverse-search pass with a 40-value constant basis generated a complete authorial candidate of 277,691 instructions, reducing the prior 278,236 total by 545 (0.20%). All 1,000 programs passed replay validation and all 41 unit tests pass. The remaining gap to the 124,842 reference is 152,849; this experiment does not meet the target.
- Scheduling seeded target construction by estimated balanced-radix cost reduced the validated authorial incumbent from 277,691 to 277,478 instructions (213 fewer, 0.08%). All 1,000 programs passed the CLI replay validator. The remaining gap to the 124,842 reference is 152,636; the objective is still unmet.
- A future-use-aware register retention pass improved 30 of 80 benchmark puzzles and reduced their combined score by 136 instructions. The full 1,000-puzzle authorial run scored 276,942, 536 below the previous 277,478 incumbent; all programs passed the CLI replay validator. The remaining gap to the 124,842 reference is 152,100, so the target remains unmet.
- A greedy dynamic schedule selects each next target by estimated marginal cost against current registers. The 40-constant variant scored 276,725; the 16-constant variant improved that by 1,411 to 275,314; and the 8-constant variant saved a further 672, reaching 274,642 across all 1,000 puzzles. The 8-constant candidate passed full replay validation; the 44-test suite passes. The remaining gap to the 124,842 reference is 149,800, so the target remains unmet.
- A greedy shared-cone optimizer compared every observed producer for each required target, then kept the shorter fully replayed result. It shortened puzzle `scored_0549` by one instruction and left the other 999 programs unchanged, for a validated authorial total of 274,641. All 45 unit tests pass. The remaining gap to the 124,842 reference is 149,799; the objective remains unmet.
- A persistent-expression closure builds bounded two-operation expressions from the retained start and constant registers, then compares them against live one-step constructions. Its checkpointed 1,000-puzzle run improved 78 programs by 279 instructions, reaching 274,362; all 1,000 rows passed replay validation and the 47-test suite passed. The remaining gap to 124,842 is 149,520, so the strict authorial objective remains unmet.
- Expression-factor search extends the persistent closure by using retained expressions as exact factors of unsolved targets. Its checkpointed 1,000-puzzle run improved 91 programs, saved 6,400 instructions, and reached 273,994 with no regressions; all rows passed replay validation and all 49 tests pass. The remaining gap to 124,842 is 149,152, so the strict authorial objective remains unmet.
- Expanding the exact divisor catalog through 257 produced a candidate of 273,926 against the earlier 274,362 incumbent. Per-puzzle selection against the latest 273,994 candidate improved 27 puzzles by 125 instructions, with no regressions; the merged authorial output passed replay validation across all 1,000 puzzles and all 50 unit tests pass. The remaining gap to 124,842 is 149,027, so the strict objective remains unmet.
- Deterministic 64-bit primality testing and Pollard rho factorization exposed divisors larger than 257. The full candidate improved 79 puzzles by 313 instructions to 273,681, with no per-puzzle regressions; all 1,000 rows passed replay validation and all 51 unit tests pass. The remaining gap to 124,842 is 148,839, so the strict objective remains unmet.
- Expanding the positional radix catalog to bases 2–64 improved 192 puzzles and saved 1,189 instructions over the Pollard-factor candidate, reaching 272,492 with no regressions. All 1,000 rows passed replay validation and the 51-test suite passed. The remaining gap to 124,842 is 147,650, so the strict objective remains unmet.
- Expanding the positional radix catalog to bases 2–128 and selecting the shortest program per puzzle improved 283 puzzles and saved 1,704 instructions over the 272,492 candidate, reaching 270,788 with no per-puzzle regressions. All 1,000 rows passed replay validation; the 51-test suite passed for the expanded solver configuration. The remaining gap to 124,842 is 145,946, so the strict objective remains unmet.
- Georgy Mamarin's public frontier (version 54) was checked against an earlier portfolio and did not shorten any puzzle program.
- A follow-up public frontier audit compared Ozertuu v193, Su-YongAn v1, OpenAmer v2, Fire_Fir v1, Alex Chilton Rudolph v778, DeepIOS v1, Kindasomethin's exact 124,906 checkpoint, and AlekseiProvorov Cut & Regrow v33. None shortened the 124,842-step portfolio; their combined exact merge also stayed at 124,842. No duplicate or non-improving Kaggle submission was made. Two cited datasets remained unavailable through KaggleHub due to HTTP 403 and were not evaluated.
- Third-party source attribution and license details are recorded in [THIRD_PARTY.md](THIRD_PARTY.md); portfolio data and generated submissions remain excluded from Git.

## Reproduction

Install the package, place Kaggle's competition files under the local ignored `data/` directory, then run:

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
python -m santa_elf solve data/puzzles.csv artifacts/submission.csv
python -m santa_elf validate data/puzzles.csv artifacts/submission.csv
```

The downloaded datasets and generated submissions are excluded from Git. The recorded Kaggle score confirms that the submission was received and scored; it does not establish that the heuristic is globally optimal or guarantee overall leaderboard placement.

