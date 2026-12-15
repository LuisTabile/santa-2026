# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The latest **authorial** candidate uses no public solution rows and totals **235,500 instructions** across all 1,000 scored puzzles. It is fully replay-validated. A full MILP graph-union sweep saved 147 instructions from the preceding 235,657 checkpoint; a shared target-difference search saved 10 more across seven puzzles. A follow-up with a ten-second MILP limit found no gains in 24 puzzles, including the most expensive cases. It remains **110,658 above** the 124,842 reference. This is a local candidate result, not a Kaggle submission score.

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

### Authorial solver experiments (December 14, 2026)

The authorial solver generates programs from puzzle inputs only and does not read public solution rows. Alongside binary, signed-binary, windowed, and radix constructions, it compares seeded reverse-search passes, factor-aware decompositions, dynamic target scheduling, and shared target-producer cones. Deterministic Miller–Rabin and Pollard rho factorization add larger exact divisors to the search. The earlier radix and reverse-anchor experiments reduced the authorial candidate to **266,283**. Value-DAG compaction with register-pressure scheduling and local producer rewrites reduced it to **263,619**. A full direct-target rewrite pass produced **263,391** instructions. A second full pass added one-operation helper values and lowered the validated total to **263,139** across all 1,000 puzzles, 138,297 above the 124,842 reference. It improved 100 programs and saved 252 instructions over the direct-rewrite candidate. Details and reproduction commands are in [the solver research plan](docs/authorial-solver-plan.md).

The latest fully replay-validated authorial candidate totals **235,500 instructions**, which remains 110,658 above the 124,842 reference score. After the 261,383 checkpoint, randomized target order, shared product routes, and internal producer rewrites reduced the candidate to 252,024. A broader target-derived route catalog lowered it to 251,471. Eighteen seeded native beam-search batches then saved 4,738 instructions across 432 puzzle evaluations, reaching 246,733. Thirty-five completed follow-up pilots saved a further 4,292 instructions, reaching 242,441. A bounded native pass then saved five more. The scaled-difference search saved 228 instructions across 108 puzzle evaluations in two passes, and a checkpointed native-search pilot saved 28, reaching 242,182. A full pass recombining 33 local authorial value graphs then saved 4,346 instructions across 450 improved programs from the 241,782 local baseline, reaching 237,436. A second pass expanded the local source catalog and reached 237,191. Twenty-four subsequent native beam-search batches evaluated 192 puzzle cases, produced 56 strict improvements, and saved 1,532 instructions, reaching 235,659. Graph recombination reached 235,658; a complete 1,000-puzzle MILP graph-union sweep with one-second solver limits saved another 147, reaching 235,510. A newly implemented shared target-difference search then improved seven puzzles and saved 10 additional instructions, reaching **235,500**. The candidate passed independent CLI validation. Every authorial program was generated from puzzle inputs and local solver code, independently of public solution rows. The 124,842 target remains unmet.

Reproduce the expanded graph-recombination pass with `python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-recombination-shuffled-full-seed20261284.csv --output artifacts/authorial-graph-union-expanded-full-20261287.csv --hard-count 1 --hard-offset 0 --random-count 999 --workers 8 --strategy greedy --two-step --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16 --producer-search-limit 4` and provide the locally generated `--alternate` CSV inputs recorded in [the solver research plan](docs/authorial-solver-plan.md). It checkpoints each completed puzzle and retains the baseline when no strictly shorter program is found. Full validation reported 237,191 instructions across 1,000 programs.

Earlier native-search experiments are retained in [the solver research plan](docs/authorial-solver-plan.md). Fresh randomized samples produced occasional gains: an eight-puzzle beam-8 comparison saved 94 instructions; three 24-puzzle beam-8 samples saved 297, 158, and 197; three later beam-4 samples saved 277, 90, and 275; and width-256/512 continuation batches also found isolated strict improvements. Reaching the reference requires a substantially stronger search method than the bounded native pilots tested so far.

Reproduce the latest improvement with `python scripts/run_checkpointed_native_pilot.py --baseline artifacts/authorial-scaled-difference-wide-seed20261275.csv --output artifacts/authorial-native-beam-checkpointed-seed20261277.csv --seed 20261277 --hard-count 1 --random-count 23 --width 32 --depth 6 --seeds 192 --anchors 384 --expansions 250000 --candidate-slack 3 --candidate-limit 16 --puzzle-beam 4 --timeout 120`, then validate with `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-checkpointed-seed20261277.csv`. It saved 28 instructions across two of 24 sampled puzzles in 608.10 seconds and writes a complete fallback-preserving checkpoint after each case. The prior scaled-difference pass saved two instructions in 117.01 seconds; its full-pass predecessor saved 226 across 106 puzzles in 2,880.48 seconds. The method and results are documented in [the solver research plan](docs/authorial-solver-plan.md).

Reproduce the latest gain from the preceding local checkpoint with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width256-seed20261268.csv --output artifacts/authorial-native-beam-width256-seed20261269.csv --hard-count 1 --random-count 23 --seed 20261269 --width 256 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8`, then validate with `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-width256-seed20261269.csv`. This run saved 147 instructions across five of 24 sampled puzzles in 2,102.19 seconds. The previous width-256 runs with seeds 20261265 and 20261267 saved 279 and 37 instructions; the width-128 run with seed 20261266 saved 43. The latest complete candidate remains locally generated and fully replay-validated.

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

