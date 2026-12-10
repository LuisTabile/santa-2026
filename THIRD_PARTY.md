# Third-Party Materials

## Santa 2026 Elf Calculator: Programs + Experiments

The locally downloaded `best_programs.csv` portfolio is from [Asterios Panoras's Kaggle dataset](https://www.kaggle.com/datasets/asteriospanoras/santa-2026-elf-programs-and-experiments), version 597 (snapshot dated December 4, 2026). The dataset and public programs are released under the Apache License 2.0. The portfolio identifies the public source of each program in its `source` column; the programs remain attributable to those authors and works.

The portfolio file is kept under the ignored `artifacts/public_sources/` directory and is not committed to this repository. Each candidate is independently replayed against the corresponding local competition puzzle before selection. See the dataset page for full credits and license details.

## Santa 2026 Verified Frontier Programs

The latest candidate also uses `submission.csv` from [ZhuRunda's Kaggle dataset](https://www.kaggle.com/datasets/zhurunda/santa-2026-verified-frontier-programs), version 61 (downloaded December 9, 2026). Kaggle identifies this dataset's license as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The dataset describes the file as an exact-replay-verified 124,908-step frontier submission. The downloaded file is stored under ignored `artifacts/public_sources/` and is not committed here. We independently replayed its programs with this repository's simulator before use.

## Santa 2026 Frontier Programs

The best submitted merge also uses the public `submission.csv` from [Ishan Karnick's Kaggle dataset](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs), version 1300 (downloaded December 9, 2026). Its README states Apache License 2.0 and notes that CC0 programs from alexchilton retain CC0 status. The merged CSV is kept under ignored `artifacts/`; its selected programs are independently replayed before use. Consult the dataset's README and credits for source-level attribution and license details.

[Georgy Mamarin's Santa 2026 Public Frontier dataset](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages), version 54, was evaluated as an additional candidate. Its verified programs did not improve any puzzle in the submitted portfolio, and none were selected. The dataset specifies `Other (specified in description)` as its license; its materials were used only for local evaluation and are not redistributed in this repository.

## Santa 2026 Deep Rebuild Annealing

The latest submission incorporates shorter programs from [GoodPJW's Kaggle notebook](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-842), version 83 (December 9, 2026). The notebook declares Apache License 2.0. Its public `submission.csv` and `submission_live_merge.csv` outputs were downloaded for local comparison; only replay-validated programs shorter than the current baseline were selected. Notebook source and search-engine code were not copied into this repository. Refer to the notebook for upstream credits and implementation details.
