# Santa 2026 - The Elf Calculator

A reproducible Python solution framework for Kaggle's Santa 2026 arithmetic-programming competition.

## Current status

The rules, execution simulator, deterministic starter solver, CSV writer, and submission validator are implemented. The starter solver constructs every positive target from `1` using binary doubling and addition. It is designed to produce valid programs, not to claim competitive optimality. The scored and practice data are still required to benchmark and improve the strategy.

## Requirements

- Python 3.10 or newer
- No runtime third-party dependencies

## Commands

Install the local package before running tests or using the installed command:

```powershell
python -m pip install -e .
```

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

After installation, use `santa-elf solve ...` or `santa-elf validate ...`. If the Python scripts directory is not on `PATH`, invoke the same commands through `python -m santa_elf`.

Puzzle input CSV columns are `id`, `starting_values`, `targets`, `value_limit`, and `registers`. Array columns contain JSON. Submission CSV columns are exactly `id` and `program`, with each program represented as a JSON array of four-element instructions.

## Current solver strategy and limits

The solver creates `1` lazily by exact self-division, caches values in the 48-register bank, and chooses between ordinary binary prefixes and a non-adjacent signed-binary representation. It compares these paths with factored forms such as `known * operand`, `known * operand + known`, and `known * operand - known`. Signed representations are used only when every intermediate value stays within `value_limit`. Targets already present in initial values are covered at zero cost. This remains a heuristic rather than an optimal addition-chain solver.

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

See the [official dataset evaluation](docs/baseline-evaluation.md) for measured results against Kaggle's scored puzzles and sample submission.
