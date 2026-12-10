# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The windowed signed-digit solver was replayed and validated against all 1,000 scored puzzles, compared with Kaggle's provided sample, and submitted successfully. Kaggle assigned the current submission a public score of **946,817**.

| Measure | Official sample | This solver |
|---|---:|---:|
| Total instructions | 1,490,379 | **946,817** |
| Valid programs | 1,000 | 1,000 |
| Maximum instructions per program | 2,873 | 2,127 / 4,096 allowed |
| Maximum program-cell size | — | 30,518 / 131,072 bytes allowed |

This solver uses 543,562 fewer instructions than the sample, a 36.5% reduction. It is a deterministic heuristic, not a proof of optimality or a guarantee of overall leaderboard placement. See [the evaluation report](docs/baseline-evaluation.md) for practice-set results and reproduction details.

## Solver approach

For each target, the solver evaluates reusable constructions based on:

- ordinary binary prefixes;
- non-adjacent signed-binary digits with widths 2–4, when all intermediate values remain within the puzzle's limit;
- direct operations and factored forms using values already held in registers.

It reuses cached register values, protects operands needed by a selected construction, and validates every generated program with a separate reference simulator before writing the submission CSV.

## Quick start

Requires Python 3.10 or newer. The runtime has no third-party dependencies.

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
```

Download the competition files from Kaggle after joining the competition, then place them in the local `data/` directory. The directory is ignored by Git because the competition rules restrict redistribution of competition data.

Generate and validate the scored submission:

```powershell
python -m santa_elf solve data/puzzles.csv artifacts/submission.csv
python -m santa_elf validate data/puzzles.csv artifacts/submission.csv
```

The validator checks the exact submission columns and puzzle IDs, parses every instruction, replays all arithmetic, verifies target coverage, and enforces register, instruction-count, value, and CSV-cell-size limits. It reports the aggregate instruction count used by the competition metric.

The CLI is also available as `santa-elf` after installation. If the Python scripts directory is not on `PATH`, use `python -m santa_elf` as shown above.

## Repository layout

```text
src/santa_elf/       Puzzle models, solver, simulator, CSV I/O, and CLI
tests/               Rule, solver, and submission-format tests
docs/                Official-dataset evaluation and benchmark results
data/                Local Kaggle downloads; excluded from Git
artifacts/            Generated submissions and reports; excluded from Git
PLAN.md              Implementation scope and completion status
```

## Competition-data handling

Competition datasets and generated submission files are kept locally under the ignored `data/` and `artifacts/` directories. Do not commit or redistribute competition data. Review the current [Kaggle competition rules](https://www.kaggle.com/competitions/santa-2026/rules) before using or sharing any competition material.

