# Third-Party Materials

## Santa 2026 Elf Calculator: Programs + Experiments

The locally downloaded `best_programs.csv` portfolio is from [Asterios Panoras's Kaggle dataset](https://www.kaggle.com/datasets/asteriospanoras/santa-2026-elf-programs-and-experiments), version 597 (snapshot dated December 4, 2026). The dataset and public programs are released under the Apache License 2.0. The portfolio identifies the public source of each program in its `source` column; the programs remain attributable to those authors and works.

The portfolio file is kept under the ignored `artifacts/public_sources/` directory and is not committed to this repository. Each candidate is independently replayed against the corresponding local competition puzzle before selection. See the dataset page for full credits and license details.

## Santa 2026 Verified Frontier Programs

The latest candidate also uses `submission.csv` from [ZhuRunda's Kaggle dataset](https://www.kaggle.com/datasets/zhurunda/santa-2026-verified-frontier-programs), version 61 (downloaded December 9, 2026). Kaggle identifies this dataset's license as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The dataset describes the file as an exact-replay-verified 124,908-step frontier submission. The downloaded file is stored under ignored `artifacts/public_sources/` and is not committed here. We independently replayed its programs with this repository's simulator before use.

## Santa 2026 Frontier Programs

The best submitted merge also uses the public `submission.csv` from [Ishan Karnick's Kaggle dataset](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs), version 1300 (downloaded December 9, 2026). Its README states Apache License 2.0 and notes that CC0 programs from alexchilton retain CC0 status. The merged CSV is kept under ignored `artifacts/`; its selected programs are independently replayed before use. Consult the dataset's README and credits for source-level attribution and license details.

A newer version 2271 snapshot was retrieved on December 21, 2026 and produced a locally replay-validated 124,156-instruction candidate. Its source CSV remains under ignored `artifacts/public_sources/`; the programs are not redistributed by this repository. Source-level credits and inherited licenses are documented in the dataset's `CREDITS.md`. The experiment and validation details are in [the v2271 report](docs/public-frontier-v2271-results.md).

[Georgy Mamarin's Santa 2026 Public Frontier dataset](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages), version 54, was evaluated as an additional candidate. Its verified programs did not improve any puzzle in the submitted portfolio, and none were selected. The dataset specifies `Other (specified in description)` as its license; its materials were used only for local evaluation and are not redistributed in this repository.

## Santa 2026 Deep Rebuild Annealing

The latest submission incorporates shorter programs from [GoodPJW's Kaggle notebook](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-842), version 83 (December 9, 2026). The notebook declares Apache License 2.0. Its public `submission.csv` and `submission_live_merge.csv` outputs were downloaded for local comparison; only replay-validated programs shorter than the current baseline were selected. Notebook source and search-engine code were not copied into this repository. Refer to the notebook for upstream credits and implementation details.

## Additional Public Frontier Audit

The following public program files were downloaded and compared locally with the 124,842-step portfolio. No rows were selected from these candidates, so they did not affect the submitted file:

- [Ozertuu's SOTA Portfolio notebook](https://www.kaggle.com/code/ozertuu/santa-2026-sota-portfolio-lb-124-842), version 193; the notebook declares Apache License 2.0.
- [Su-YongAn's 125,303 program dataset](https://www.kaggle.com/datasets/suyongan/santa-2026-elf-calculator-125303-programs), version 1; Apache License 2.0.
- [OpenAmer's verified merge](https://www.kaggle.com/datasets/amersacirovic/santa-2026-verified-merge-125229), version 2; CC0 1.0.
- [Fire_Fir's verified frontier](https://www.kaggle.com/datasets/firefir/santa-2026-verified-frontier-125235), version 1; dataset page lists CSV files, and no separate license was recorded in the downloaded artifact.
- [Alex Chilton's Rudolph programs](https://www.kaggle.com/datasets/alexchilton/santa-2026-rudolph-programs), version 778; no dataset license file was present in the downloaded version.
- [DeepIOS's 124,849 verified frontier](https://www.kaggle.com/datasets/deepios/santa-2026-verified-frontier-124849), version 1; Apache License 2.0.
- [Kindasomethin's exact portfolio checkpoints](https://www.kaggle.com/datasets/kindasomethin/santa-2026-exact-portfolio-checkpoints), version 147; Kaggle labels the dataset `Other`. Its README notes that upstream Apache-2.0 and CC0 materials retain their licenses, while some Kaggle outputs have no separate license.
- [AlekseiProvorov's Cut & Regrow notebook](https://www.kaggle.com/code/leoprovorov/cut-regrow-value-set-search-santa-2026), version 33; Apache License 2.0.

KaggleHub returned HTTP 403 for the GPU-IO and Basin & Lineage datasets referenced by the public notebook, so their files were not locally evaluated. Downloaded candidate artifacts are kept under ignored `artifacts/public_sources/` and are not redistributed by this repository.
