# Official Dataset Evaluation

## Dataset and method

Evaluation used Kaggle's `puzzles.csv` (1,000 scored puzzles), `practice_puzzles.csv` (200 practice puzzles), and `sample_submission.csv`. The downloaded competition data is stored locally under `data/` and excluded from Git because the competition rules restrict distribution to participants.

The reference programs in `sample_submission.csv` and the generated programs were both replayed using this repository's independent simulator and submission validator. The score is the total number of instructions across all puzzles; lower is better.

## Scored puzzles

| Measure | Kaggle sample | Signed-digit solver |
|---|---:|---:|
| Valid puzzle programs | 1,000 | 1,000 |
| Total instructions | 1,490,379 | 1,054,594 |
| Maximum instructions in one program | 2,873 | 2,532 |
| Maximum UTF-8 bytes in one program cell | Not measured here | 35,959 |
| Puzzles with fewer instructions than the sample | — | 1,000 |

The generated programs save 435,785 instructions, a 29.2% reduction relative to the official sample. The largest generated program uses 2,532 of the 4,096 allowed instructions, and its largest cell uses 35,959 of the 131,072 allowed bytes. All 1,000 programs passed replay and format validation.

Reproduce generation and validation after downloading the official files into `data/`:

```powershell
python -m santa_elf solve data/puzzles.csv artifacts/submission.csv
python -m santa_elf validate data/puzzles.csv artifacts/submission.csv
```

## Practice puzzles

The signed-digit solver produced 220,973 instructions over all 200 practice puzzles, compared with 245,714 from the preceding binary-prefix heuristic. This is a reduction of 24,741 instructions (10.1%). The improvements appeared in every generator family:

| Family | Puzzles | Binary-prefix heuristic | Signed-digit solver | Instructions saved |
|---|---:|---:|---:|---:|
| Independent | 45 | 92,399 | 83,063 | 9,336 |
| Mixed | 48 | 74,916 | 67,654 | 7,262 |
| Shared | 51 | 56,867 | 50,358 | 6,509 |
| Multiplicative | 40 | 21,467 | 19,835 | 1,632 |
| Tiny | 16 | 65 | 63 | 2 |

The preceding heuristic is available at Git commit `5c81563`. Practice metadata is used only for analysis; the scored solver does not use hidden labels or external information.

## Current status

The submission artifact is reproducible and valid against the official scored dataset. The solver is a heuristic, so these results establish validity and improvement over the provided baseline, not optimality.
