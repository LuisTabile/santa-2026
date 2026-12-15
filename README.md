# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The latest **authorial** candidate uses no public solution rows and totals **235,500 instructions** across all 1,000 scored puzzles. It is fully replay-validated. A full MILP graph-union sweep saved 147 instructions from the preceding 235,657 checkpoint; a shared target-difference search saved 10 more across seven puzzles. A follow-up searches found no gains in a 24-puzzle ten-second MILP sample or a 40-puzzle residual-32 route sample. It remains **110,658 above** the 124,842 reference. This is a local candidate result, not a Kaggle submission score.

The best submitted public-portfolio solution received a Kaggle public score of **124,842**. It uses credited third-party solutions and does not meet the independent-authorial objective.

### Authorial experiment results

Each row reports the measured baseline and resulting total for that experiment. Some experiments branched from different locally generated checkpoints, so the baseline and result columns describe each run rather than one uninterrupted chain. The linked section records its method, validation, and reproduction command. The linked research plan also documents pilots that did not change the full candidate.

| Date | Experiment | Instructions | Saved | Details |
|---|---|---:|---:|---|
| Dec 14, 2026 | Radix bases and factorization | 270,788 → 268,704 | 2,084 | [Method and reproduction](docs/authorial-solver-plan.md#radix-bases-and-factorization) |
| Dec 14, 2026 | Hard-target schedule | 268,704 → 266,290 | 2,414 | [Method and reproduction](docs/authorial-solver-plan.md#hard-target-schedule) |
| Dec 14, 2026 | Reverse-anchor construction | 266,290 → 266,283 | 7 | [Method and reproduction](docs/authorial-solver-plan.md#reverse-anchor-construction) |
| Dec 14, 2026 | Value-DAG compaction | 266,283 → 263,619 | 2,664 | [Method and reproduction](docs/authorial-solver-plan.md#value-dag-compaction) |
| Dec 14, 2026 | Direct target-producer rewrites | 263,619 → 263,391 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#direct-target-producer-rewrites) |
| Dec 14, 2026 | Two-step target recipes | 263,391 → 263,139 | 252 | [Method and reproduction](docs/authorial-solver-plan.md#bounded-two-step-target-recipes) |
| Dec 14, 2026 | Candidate-graph union and native search | 263,066 → 261,426 | 1,640 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Dec 14, 2026 | Expression-factor offsets | 261,426 → 261,383 | 43 | [Method and reproduction](docs/authorial-solver-plan.md#expression-factor-offsets) |
| Dec 14, 2026 | Shared approximate-product routes | 261,383 → 259,076 | 2,307 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 14, 2026 | Shared internal producer rewrites | 259,076 → 256,633 | 2,443 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-internal-producer-rewrites) |
| Dec 14, 2026 | Expanded product-route search | 256,633 → 252,024 | 4,609 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 14, 2026 | Expanded product-route catalog | 252,024 → 251,471 | 553 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 14, 2026 | Eighteen native beam-search batches | 251,471 → 246,733 | 4,738 | [Method and reproduction](docs/authorial-solver-plan.md#native-beam-continuation-on-fresh-random-samples) |
| Dec 14, 2026 | Native-search follow-up batches | 246,733 → 242,441 | 4,292 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-target-order-search) |
| Dec 14, 2026 | Shared scaled-difference search | 242,438 → 242,210 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-scaled-differences) |
| Dec 14, 2026 | Checkpointed native search | 242,210 → 242,182 | 28 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-checkpointed-native-search) |
| Dec 14, 2026 | Initial authorial graph union | 241,782 → 237,436 | 4,346 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Dec 14, 2026 | Expanded authorial source catalog | 237,436 → 237,191 | 245 | [Method and reproduction](docs/authorial-solver-plan.md#expanded-authorial-source-catalog) |
| Dec 14, 2026 | Parent-diverse native beam continuation | 237,191 → 235,659 | 1,532 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-parent-diverse-native-beam-continuation) |
| Dec 14, 2026 | Follow-up graph recombination | 235,659 → 235,658 | 1 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-graph-recombination) |
| Dec 15, 2026 | Full MILP graph-union sweep | 235,657 → 235,510 | 147 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-full-milp-graph-union-sweep) |
| Dec 15, 2026 | Shared target differences | 235,510 → **235,500** | 10 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-target-differences) |

### Verified public portfolio merge

The project also supports selecting the shortest independently replayed program per puzzle from public portfolios. The December 4, 2026 snapshot of Asterios Panoras's Apache-2.0 dataset produced **125,213 instructions** across all 1,000 scored puzzles when merged with the local baseline. Every selected program passed this repository's simulator and submission validator. The downloaded portfolio and generated CSV remain local under ignored `artifacts/`; attribution and license details are in [THIRD_PARTY.md](THIRD_PARTY.md). This score is a locally calculated instruction total; submit the artifact to Kaggle to obtain a Kaggle score.

The best verified submission combines the ZhuRunda CC0 frontier with shorter programs from Ishan Karnick's Apache-2.0 frontier dataset (version 1300, December 9, 2026), then incorporates two one-instruction improvements published in GoodPJW's Apache-2.0 deep-rebuild notebook output. It passed full replay validation across all 1,000 puzzles and received an official Kaggle public score of **124,842 instructions**, improving our previous verified score of 124,908 by 66 instructions. The generated file is `artifacts/merged-goodpjw-latest.csv`; source attribution and license notes are in [THIRD_PARTY.md](THIRD_PARTY.md).

### Public frontier audit (December 9, 2026)

We continued checking newer public portfolios against the 124,842-step submission. Independent exact replay and per-puzzle merging of the Ozertuu v193 portfolio, Su-YongAn v1 (125,303), OpenAmer v2 (125,229), Fire_Fir v1 (125,235), Alex Chilton's Rudolph v778 (124,844), DeepIOS v1 (124,849), Kindasomethin's exact 124,906 checkpoint, and AlekseiProvorov's Cut & Regrow v33 (124,847) did not select any shorter programs. Their combined merge also remained at 124,842. No new submission was sent because none of these candidates could improve the official score.

Some Kaggle datasets cited by recent notebooks returned HTTP 403 through KaggleHub in this environment; their outputs were not evaluated. All locally downloaded candidate files remain in ignored `artifacts/public_sources/` for reproducibility and are not committed.

### Authorial solver experiments (December 14, 2026)

The authorial candidate improved through synthesis and local recombination experiments. Their measured totals and experiment-specific documentation are listed in the table above. All candidates in this section were generated from puzzle inputs and local solver code, without public solution rows.

### Authorial solver experiments (December 15, 2026)

The latest fully replay-validated authorial candidate totals **235,500 instructions**, 110,658 above the 124,842 reference. The full MILP graph-union sweep saved 147 instructions, followed by seven puzzle improvements that saved 10 more. The 24-puzzle ten-second MILP sample and the 40-puzzle residual-32 route sample found no further gains. Reproduction details and validations are linked in the table above and [research plan](docs/authorial-solver-plan.md).
Earlier native-search pilot details are retained in the [solver research plan](docs/authorial-solver-plan.md).

Detailed historical commands, including the checkpointed native-search run, are in the [solver research plan](docs/authorial-solver-plan.md).

Additional native-search pilot measurements and their reproduction commands are documented in the [solver research plan](docs/authorial-solver-plan.md).

Reproduce the latest native batch from the prior 247,039 checkpoint with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-deep-seed20261229.csv --output artifacts/authorial-native-beam-deep-seed20261230.csv --hard-count 1 --random-count 23 --seed 20261230 --width 64 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 4`, then run `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-deep-seed20261230.csv`. The earlier route and native checkpoints are ignored local artifacts; their commands and measured deltas are recorded in [the solver research plan](docs/authorial-solver-plan.md).

At that stage, the native-search chain reached **235,659** after 24 sequential width-256 batches from the validated 237,191 graph-union candidate; graph recombination then reached 235,658 before the later MILP sweep. Reproduce the native chain, including the hard-puzzle rank offsets, puzzle-level timeout, and optional parent-diverse beam, with the PowerShell loop in [the native search design](docs/native-beam-search-design.md). The graph recombination uses local authorial checkpoints only; final validation checks all 1,000 programs.

The internal-rewrite runner can be reproduced for a batch with `python scripts/run_authorial_candidate_graph_pilot.py --baseline <validated-authorial-csv> --output <output-csv> --hard-count 24 --hard-offset <rank-offset> --random-count 0 --workers 8 --strategy greedy --baseline-only --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16`. Use the preceding batch output as the next baseline; the final recorded batch used offset 384 and produced `artifacts/authorial-internal-rewrites-wide-top408.csv`. Generated artifacts are ignored by Git.

Reproduce the latest product-structure pass from the frozen 259,802 authorial CSV with `python scripts/run_shared_product_pilot.py --baseline artifacts/authorial-shared-product-residual512-all-pilot.csv --output artifacts/authorial-shared-product-residual1024-all-pilot.csv --limit 671 --workers 6 --milp-time-limit 2 --residual-limit 1024`. The scored puzzle CSV must be available at `data/puzzles.csv`. The runner discovers eligible routes from puzzle targets only; baseline programs are local authorial fallbacks and source graphs, never public portfolio rows. Details and earlier score checkpoints are in [the solver research plan](docs/authorial-solver-plan.md).

The native search kernel is written in Rust and explores bounded backward arithmetic paths, including quotient-plus-remainder lifts. It keeps a small beam of partial puzzle DAGs, scores them by compiled instructions plus estimated reuse among remaining targets, and tests up to eight near-best target recipes per state. Python independently replays every candidate and retains the local baseline when a native program is longer. Reproduce the latest frozen pilot with `python scripts/run_native_beam_pilot.py --width 32 --depth 6 --seeds 192 --anchors 384 --expansions 250000 --candidate-slack 2 --candidate-limit 8 --target-orders ascending --puzzle-beams 4`. Search design, score deltas, and current limits are documented in [the native search plan](docs/native-beam-search-design.md).

The value-DAG compactor extracts intermediate values from a locally generated candidate, shares repeated values, retains target dependencies, and reallocates the 48 registers. It also tests new one-step `+`, `-`, `*`, and exact `/` producers for target nodes using values observed elsewhere in that same authorial program. `AuthorialSynthesisSolver` applies the base compaction automatically. Reproduce the current checkpointed rewrite with `python scripts/run_target_recipe_rewrites.py`; it reads frozen local authorial candidates, validates every accepted rewrite, and writes ignored CSVs under `artifacts/`. After that pass completes, `python scripts/run_two_step_target_recipes.py` optionally tests a new helper value made in one operation and used to reach a target in a second operation.

The shared-expression-factor experiment was also measured on practice data and on a small scored pilot. Its practice result is not a controlled comparison because the solver configuration differs from that of the scored incumbent. The scored pilot produced only seven net instructions of improvement across its first 12 puzzles, and a corrected exact-cost benchmark exceeded the practical runtime budget. It was not promoted as a full pass. See [the research plan](docs/authorial-solver-plan.md) for experiment details.

A separate authorial extension searches constructions where a locally generated expression factor is multiplied by a quotient and then adjusted by a live register value. On six difficult scored puzzles, this reduced the selected incumbent total by 20 instructions across three puzzles, with no regressions. The full checkpointed pass stopped at 142 of 1,000 searches after more than 8,200 CPU seconds per worker without checkpoint progress; its preserved partial total of 265,976 remains above the compacted candidate. A reverse-anchor regeneration pilot on five costliest puzzles produced no wins and took about 15 minutes. Details and reproduction commands are in [the solver research plan](docs/authorial-solver-plan.md).

To reproduce the 266,290 baseline, place the scored puzzle CSV at `data/puzzles.csv` and the validated 268,704-instruction candidate at `artifacts/authorial-synthesis-radices-256.csv`. Run `python scripts/run_hard_target_schedule.py`. To reproduce the latest 266,283 candidate, keep the baseline at `artifacts/authorial-synthesis-hard-target-schedule.csv` and run `python scripts/run_reverse_anchor_sample.py`. Validate `artifacts/authorial-synthesis-reverse-anchor-sample.csv` with `python -m santa_elf validate data/puzzles.csv artifacts/authorial-synthesis-reverse-anchor-sample.csv`. Generated CSV files remain under ignored `artifacts/`.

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

