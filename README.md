# Santa 2026 - The Elf Calculator

A reproducible Python solution framework for Kaggle's Santa 2026 arithmetic-programming competition.

## Current status

The rules, execution simulator, deterministic starter solver, CSV writer, and submission validator are implemented. The starter solver constructs every positive target from `1` using binary doubling and addition. It is designed to produce valid programs, not to claim competitive optimality. The scored and practice data are still required to benchmark and improve the strategy.

## Requirements

- Python 3.10 or newer
- No runtime third-party dependencies

## Commands

Run the test suite with:

```powershell
python -m unittest discover -s tests -v
```

Generate a submission from a puzzle CSV:

```powershell
python -m santa_elf solve data/puzzles.csv artifacts/submission.csv
```

Validate a generated submission independently:

```powershell
python -m santa_elf validate data/puzzles.csv artifacts/submission.csv
```

Install the command-line entry point locally with `python -m pip install -e .`, then use `santa-elf solve ...` or `santa-elf validate ...`.

Puzzle input CSV columns are `id`, `starting_values`, `targets`, `value_limit`, and `registers`. Array columns contain JSON. Submission CSV columns are exactly `id` and `program`, with each program represented as a JSON array of four-element instructions.

## Current solver strategy and limits

The initial strategy creates `1` by exact self-division and forms each target from its binary representation. For a target `n > 0`, it needs at most `2 * floor(log2(n))` arithmetic instructions after creating `1`. It retains one register containing `1`, uses another as an accumulator, and chooses a register within the fixed 48-register bank. Targets already present in initial values are covered at zero cost. All generated intermediate values are positive and no greater than the target.

This is a correctness baseline, not an optimized final strategy. Practice-set analysis and alternative addition-chain/factorization strategies are needed to lower the total score. Do not claim final readiness until the official scored file has been processed and the validator succeeds for all 1,000 IDs.

## Competition limits encoded by the validator

- 48 registers indexed 0 through 47
- 4,096 instructions per program
- 131,072 UTF-8 bytes per program cell
- Operators `+`, `-`, `*`, and `/`
- Positive integer values bounded by each puzzle's `value_limit`
- Every target must appear at least once
- Submission header `id,program`, with each scored ID exactly once

See [PLAN.md](PLAN.md) for the complete implementation plan and the entry/data dependency.
