# Public Frontier v2271 Result

## Objective and baseline

This experiment compared the Kaggle-hosted Ishan Karnick public frontier snapshot retrieved on December 21, 2026 (dataset version 2271) with the repository's locally verified 124,842-instruction portfolio. The source dataset README reports 124,156 instructions. The dataset is licensed Apache 2.0 and retains the original CC0 license for alexchilton programs. See the [dataset and its credits](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs/versions/2271).

## Method

Use the repository's `merge` command to select the shortest exact-replay-valid program for each puzzle from the incumbent and the downloaded `submission.csv`. Keep the incumbent on ties. Then validate the complete merged output against the local official `data/puzzles.csv` with the independent repository simulator.

## Result

| Measure | Result |
|---|---:|
| Incumbent score | 124,842 |
| Merged candidate score | **124,156** |
| Instructions saved | **686** |
| Rows selected from the new source | 335 |
| Rows unchanged from the incumbent | 665 |
| Regressions | 0 |
| Programs replay-validated | 1,000 / 1,000 |

The candidate strictly improves the local public baseline and is eligible for integration. This is a locally replay-validated candidate score; it has not yet been submitted to Kaggle.

## Reproduction

Download dataset version 2271 from Kaggle into the ignored `artifacts/public_sources/` directory. With the official puzzle file and the incumbent portfolio available locally:

```powershell
python -m santa_elf merge `
  data/puzzles.csv `
  artifacts/public-frontier-v2271-merged.csv `
  artifacts/public_sources/ishankarnick-v2271/submission.csv `
  --baseline artifacts/merged-new-public-batch.csv
python -m santa_elf validate data/puzzles.csv artifacts/public-frontier-v2271-merged.csv
```

The merge command replays candidate programs before selecting them. Generated portfolio CSVs remain ignored and are not redistributed by this repository.
