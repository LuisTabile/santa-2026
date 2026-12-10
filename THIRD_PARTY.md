# Third-Party Materials

## Santa 2026 Elf Calculator: Programs + Experiments

The locally downloaded `best_programs.csv` portfolio is from [Asterios Panoras's Kaggle dataset](https://www.kaggle.com/datasets/asteriospanoras/santa-2026-elf-programs-and-experiments), version 597 (snapshot dated December 4, 2026). The dataset and public programs are released under the Apache License 2.0. The portfolio identifies the public source of each program in its `source` column; the programs remain attributable to those authors and works.

The portfolio file is kept under the ignored `artifacts/public_sources/` directory and is not committed to this repository. Each candidate is independently replayed against the corresponding local competition puzzle before selection. See the dataset page for full credits and license details.

## Santa 2026 Verified Frontier Programs

The latest candidate also uses `submission.csv` from [ZhuRunda's Kaggle dataset](https://www.kaggle.com/datasets/zhurunda/santa-2026-verified-frontier-programs), version 61 (downloaded December 9, 2026). Kaggle identifies this dataset's license as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The dataset describes the file as an exact-replay-verified 124,908-step frontier submission. The downloaded file is stored under ignored `artifacts/public_sources/` and is not committed here. We independently replayed its programs with this repository's simulator before use.
