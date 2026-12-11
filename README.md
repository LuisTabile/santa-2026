# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The latest **authorial** solver uses no public solution rows and totals **274,641 instructions** across all 1,000 scored puzzles. It is fully replay-validated and remains **149,799 instructions above** the 124,842 public portfolio reference below. The experiment and reproducible commands are documented under [Authorial solver experiments](#authorial-solver-experiments-december-11-2026). This is a local candidate result, not a Kaggle submission score.

Separately, the best submitted public-portfolio solution received a Kaggle public score of **124,842**. It uses credited third-party solutions and does not meet the independent-authorial objective.

The windowed signed-digit solver was replayed and validated against all 1,000 scored puzzles, compared with Kaggle's provided sample, and submitted successfully. Kaggle assigned the current submission a public score of **946,817**.

| Measure | Official sample | This solver |
|---|---:|---:|
| Total instructions | 1,490,379 | **946,817** |
| Valid programs | 1,000 | 1,000 |
| Maximum instructions per program | 2,873 | 2,127 / 4,096 allowed |
| Maximum program-cell size | — | 30,518 / 131,072 bytes allowed |

This solver uses 543,562 fewer instructions than the sample, a 36.5% reduction. It is a deterministic heuristic, not a proof of optimality or a guarantee of overall leaderboard placement. See [the evaluation report](docs/baseline-evaluation.md) for practice-set results and reproduction details.

### Verified public portfolio merge

The project also supports selecting the shortest independently replayed program per puzzle from public portfolios. The December 4, 2026 snapshot of Asterios Panoras's Apache-2.0 dataset produced **125,213 instructions** across all 1,000 scored puzzles when merged with the local baseline. Every selected program passed this repository's simulator and submission validator. The downloaded portfolio and generated CSV remain local under ignored `artifacts/`; attribution and license details are in [THIRD_PARTY.md](THIRD_PARTY.md). This score is a locally calculated instruction total; submit the artifact to Kaggle to obtain a Kaggle score.

The best verified submission combines the ZhuRunda CC0 frontier with shorter programs from Ishan Karnick's Apache-2.0 frontier dataset (version 1300, December 9, 2026), then incorporates two one-instruction improvements published in GoodPJW's Apache-2.0 deep-rebuild notebook output. It passed full replay validation across all 1,000 puzzles and received an official Kaggle public score of **124,842 instructions**, improving our previous verified score of 124,908 by 66 instructions. The generated file is `artifacts/merged-goodpjw-latest.csv`; source attribution and license notes are in [THIRD_PARTY.md](THIRD_PARTY.md).

### Public frontier audit (December 9, 2026)

We continued checking newer public portfolios against the 124,842-step submission. Independent exact replay and per-puzzle merging of the Ozertuu v193 portfolio, Su-YongAn v1 (125,303), OpenAmer v2 (125,229), Fire_Fir v1 (125,235), Alex Chilton's Rudolph v778 (124,844), DeepIOS v1 (124,849), Kindasomethin's exact 124,906 checkpoint, and AlekseiProvorov's Cut & Regrow v33 (124,847) did not select any shorter programs. Their combined merge also remained at 124,842. No new submission was sent because none of these candidates could improve the official score.

Some Kaggle datasets cited by recent notebooks returned HTTP 403 through KaggleHub in this environment; their outputs were not evaluated. All locally downloaded candidate files remain in ignored `artifacts/public_sources/` for reproducibility and are not committed.

### Authorial solver experiments (December 11, 2026)

The authorial solver generates programs from puzzle inputs only and does not read public solution rows. Its positional constructor compares binary, signed-binary, windowed, ordinary radix, and balanced signed-radix Horner encodings in every base from 2 through 32, plus 40, 48, 64, 128, 256, 512, and 1,024. It tests seeded reverse-search bases of 8, 16, and 40 constants for each puzzle and orders seeded passes by estimated balanced-radix construction cost. A bounded factor-aware pass also tests small-prime decompositions and reusable common target factors, then keeps a shorter result only when the local simulator confirms full target coverage. Dead-code elimination now also compares dependency cones for every observed occurrence of each required target and keeps the greedy shared-cone result only when full replay confirms it is shorter. The resulting authorial candidate scored **274,641 instructions** across all 1,000 scored puzzles and passed replay validation, improving the prior 274,642 result by one instruction, the 275,314 result by 673 (0.24%), and the earlier 277,478 result by 2,837 (1.02%). It remains 149,799 instructions above the 124,842 reference. The solver uses future-use-aware register eviction and compares static target order with a dynamic schedule that chooses each next target by estimated marginal cost in current registers. A deterministic 40-puzzle benchmark found that the 8-constant dynamic schedule saved 27 instructions over the 16-constant incumbent (6 wins); across all 1,000 puzzles it saved 672 instructions. The 16-constant dynamic pass saved 1,411 over the 40-constant dynamic incumbent, while the 40-constant pass saved 217 over the preceding static incumbent. A separate 80-puzzle future-retention benchmark saved 136 instructions (30 wins). Earlier steps include dense-radix reducing 280,580 to 278,630 (0.69%), adaptive constant bases improving 295,050 by 12,359 instructions (4.2%), and balanced signed-radix reducing 317,754 to 295,050 (7.1%). On the first 40 scored puzzles, fixed bases of 16, 32, and 40 scored 12,471, 12,046, and 12,147 respectively. Adding radix bases 256, 512, and 1,024 to the earlier sparse search reduced that sample to 11,820. The previous complete radix-16 generation scored 368,703, and the earlier decimal-only generation scored 435,542. The depth-2 configuration capped at base 16 generated and validated all 200 practice programs at **75,841 instructions**, down from 164,089 in the preceding authorial version. A register-pressure edge case found during the base-128 run has a regression test and allocator fix.

The best validated authorial configuration totals 274,641 instructions, which remains 149,799 above the 124,842 reference score. It has not been submitted to Kaggle. All reported authorial programs are synthesized from puzzle inputs and are independent of the public portfolio artifacts documented above. Reaching a strictly lower authorial score than 124,842 remains an open objective; no result in this repository claims to have reached it.

To reproduce the future-use-aware pass, place the scored puzzle CSV at `data/puzzles.csv` and the validated 277,478-instruction incumbent at `artifacts/authorial-synthesis-easy-first.csv`, then run `python scripts/run_future_retention.py`. To reproduce dynamic scheduling with 40 constants, use the validated 276,942-instruction future-retention CSV at `artifacts/authorial-synthesis-future-retention.csv` and run `python scripts/run_dynamic_target_order.py`. The 16-constant pass starts from `artifacts/authorial-synthesis-dynamic-order.csv` and runs with `python scripts/run_dynamic_seed16.py`; the 8-constant pass starts from its output and runs with `python scripts/run_dynamic_seed8.py`. Finally, apply shared dependency-cone selection with `python scripts/run_best_target_producer_cones.py`. Each generator checkpoints every 25 completed puzzles and writes candidates under the ignored `artifacts/` directory. Validate the latest candidate with `python -m santa_elf validate data/puzzles.csv artifacts/authorial-synthesis-best-producer-cones.csv`.

We also compared Georgy Mamarin's public frontier dataset (version 54) against an earlier candidate; it did not provide a shorter valid program. Public frontier scores are moving targets; this repository records the checked score and source snapshots, not a claim of leaderboard rank or global optimality.

## Solver approach

For each target, the solver evaluates reusable constructions based on:

- ordinary binary prefixes;
- non-adjacent signed-binary digits with widths 2–4, when all intermediate values remain within the puzzle's limit;
- direct operations and factored forms using values already held in registers.

It reuses cached register values, protects operands needed by a selected construction, and validates every generated program with a separate reference simulator before writing the submission CSV.

The authorial strategy also preserves configurable consecutive-constant bases and searches backward from each target using exact arithmetic inverses. Search depth, beam width, and maximum basis size can be configured through `AuthorialSynthesisSolver`; its current defaults use depth 2, width 16, compare bases of 8, 16, and 40 constants with the positional constructor, and use an easy-first schedule for seeded passes.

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

Merge one or more public portfolio CSVs with a validated baseline. Portfolio files must include `id` and `program` columns; invalid candidates are ignored, and the shortest valid program wins per puzzle:

```powershell
python -m santa_elf merge data/puzzles.csv artifacts/merged.csv artifacts/public_sources/asterios-v597/best_programs.csv --baseline artifacts/windowed-submission.csv
python -m santa_elf validate data/puzzles.csv artifacts/merged.csv
```

The newer complete CC0 frontier submission can be merged the same way:

```powershell
python -m santa_elf merge data/puzzles.csv artifacts/merged-latest.csv artifacts/public_sources/zhurunda-v61-submission.csv --baseline artifacts/merged-v597.csv
python -m santa_elf validate data/puzzles.csv artifacts/merged-latest.csv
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

