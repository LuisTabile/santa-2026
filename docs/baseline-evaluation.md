# Official Dataset Evaluation

## Dataset and method

Evaluation used Kaggle's `puzzles.csv` (1,000 scored puzzles), `practice_puzzles.csv` (200 practice puzzles), and `sample_submission.csv`. The downloaded competition data is stored locally under `data/` and excluded from Git because the competition rules restrict distribution to participants.

The reference programs in `sample_submission.csv` and the generated programs were both replayed using this repository's independent simulator and submission validator. The score is the total number of instructions across all puzzles; lower is better.

## Scored puzzles

| Measure | Kaggle sample | Windowed signed-digit solver |
|---|---:|---:|
| Valid puzzle programs | 1,000 | 1,000 |
| Total instructions | 1,490,379 | 946,817 |
| Maximum instructions in one program | 2,873 | 2,127 |
| Maximum UTF-8 bytes in one program cell | Not measured here | 30,518 |
| Puzzles with fewer instructions than the sample | — | 1,000 |

The generated programs save 543,562 instructions, a 36.5% reduction relative to the official sample. The largest generated program uses 2,127 of the 4,096 allowed instructions, and its largest cell uses 30,518 of the 131,072 allowed bytes. All 1,000 programs passed replay and format validation, and Kaggle assigned the submission a score of 946,817.

Reproduce generation and validation after downloading the official files into `data/`:

```powershell
python -m santa_elf solve data/puzzles.csv artifacts/submission.csv
python -m santa_elf validate data/puzzles.csv artifacts/submission.csv
```

## Practice puzzles

The windowed solver produced 196,194 instructions over all 200 practice puzzles, compared with 220,973 from the preceding width-2 signed-digit solver and 245,714 from the binary-prefix heuristic. This saves 24,779 instructions (11.2%) over width 2 and 49,520 (20.2%) over the binary-prefix heuristic:

| Family | Puzzles | Binary-prefix heuristic | Width-2 signed digits | Windowed signed digits | Saved vs. width 2 |
|---|---:|---:|---:|---:|---:|
| Independent | 45 | 92,399 | 83,063 | 70,023 | 13,040 |
| Mixed | 48 | 74,916 | 67,654 | 59,680 | 7,974 |
| Shared | 51 | 56,867 | 50,358 | 46,909 | 3,449 |
| Multiplicative | 40 | 21,467 | 19,835 | 19,518 | 317 |
| Tiny | 16 | 65 | 63 | 64 | -1 |

The preceding heuristic is available at Git commit `5c81563`. Practice metadata is used only for analysis; the scored solver does not use hidden labels or external information.

## Current status

The submission artifact is reproducible and valid against the official scored dataset. The solver is a heuristic, so these results establish validity and improvement over the provided baseline, not optimality.
