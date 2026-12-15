# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The latest **authorial** candidate uses no public solution rows and totals **235,500 instructions** across all 1,000 scored puzzles. It is fully replay-validated. The full MILP graph-union sweep saved 147 instructions from the preceding 235,657 checkpoint; the shared target-difference search saved 10 more across seven puzzles. Follow-up searches found no gains in a 24-puzzle ten-second MILP sample or a 40-puzzle residual-32 route sample. It remains **110,658 above** the 124,842 reference. This is a local candidate result, not a Kaggle submission score.

The best submitted public-portfolio solution received a Kaggle public score of **124,842**. It uses credited third-party solutions and does not meet the independent-authorial objective.

### Authorial experiment results

The table highlights experiments that changed a fully validated 1,000-puzzle candidate. Historical results retain their documented sequence, but their exact measurement dates are not available in the repository records. Dated rows use the recorded experiment day. Daily project sections below follow the commit history; the linked research plan documents methods and reproduction.
| Recorded | Experiment | Instructions | Saved | Details |
|---|---|---:|---:|---|
| Historical | Radix bases and factorization | 270,788 → 268,704 | 2,084 | [Method and reproduction](docs/authorial-solver-plan.md#radix-bases-and-factorization) |
| Historical | Hard-target schedule | 268,704 → 266,290 | 2,414 | [Method and reproduction](docs/authorial-solver-plan.md#hard-target-schedule) |
| Historical | Reverse-anchor construction | 266,290 → 266,283 | 7 | [Method and reproduction](docs/authorial-solver-plan.md#reverse-anchor-construction) |
| Historical | Value-DAG compaction | 266,283 → 263,619 | 2,664 | [Method and reproduction](docs/authorial-solver-plan.md#value-dag-compaction) |
| Historical | Direct target-producer rewrites | 263,619 → 263,391 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#direct-target-producer-rewrites) |
| Historical | Two-step target recipes | 263,391 → 263,139 | 252 | [Method and reproduction](docs/authorial-solver-plan.md#bounded-two-step-target-recipes) |
| Historical | Candidate-graph union and native search | 263,066 → 261,426 | 1,640 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Historical | Expression-factor offsets | 261,426 → 261,383 | 43 | [Method and reproduction](docs/authorial-solver-plan.md#expression-factor-offsets) |
| Historical | Shared approximate-product routes | 261,383 → 259,076 | 2,307 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Historical | Shared internal producer rewrites | 259,076 → 256,633 | 2,443 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-internal-producer-rewrites) |
| Historical | Expanded product-route search | 256,633 → 252,024 | 4,609 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Historical | Expanded product-route catalog | 252,024 → 251,471 | 553 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Historical | Eighteen native beam-search batches | 251,471 → 246,733 | 4,738 | [Method and reproduction](docs/authorial-solver-plan.md#native-beam-continuation-on-fresh-random-samples) |
| Historical | Native-search follow-up batches | 246,733 → 242,441 | 4,292 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-target-order-search) |
| Historical | Shared scaled-difference search | 242,438 → 242,210 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-scaled-differences) |
| Historical | Checkpointed native search | 242,210 → 242,182 | 28 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-checkpointed-native-search) |
| Historical | Initial authorial graph union | 241,782 → 237,436 | 4,346 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Historical | Expanded authorial source catalog | 237,436 → 237,191 | 245 | [Method and reproduction](docs/authorial-solver-plan.md#expanded-authorial-source-catalog) |
| Historical | Parent-diverse native beam continuation | 237,191 → 235,659 | 1,532 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-parent-diverse-native-beam-continuation) |
| Historical | Follow-up graph recombination | 235,659 → 235,658 | 1 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-graph-recombination) |
| Dec 15, 2026 | Full MILP graph-union sweep | 235,657 → 235,510 | 147 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-full-milp-graph-union-sweep) |
| Dec 15, 2026 | Shared target differences | 235,510 → **235,500** | 10 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-target-differences) |
| Dec 15, 2026 | Native beam continuation, round 1 | 235,500 → 235,493 | 7 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-fresh-native-beam-continuation) |
| Dec 15, 2026 | Native beam continuation, round 2 | 235,493 → **235,485** | 8 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-fresh-native-beam-continuation) |

### Verified public portfolio merge

The project also supports selecting the shortest independently replayed program per puzzle from public portfolios. The December 4, 2026 snapshot of Asterios Panoras's Apache-2.0 dataset produced **125,213 instructions** across all 1,000 scored puzzles when merged with the local baseline. Every selected program passed this repository's simulator and submission validator. The downloaded portfolio and generated CSV remain local under ignored `artifacts/`; attribution and license details are in [THIRD_PARTY.md](THIRD_PARTY.md). This score is a locally calculated instruction total; submit the artifact to Kaggle to obtain a Kaggle score.

The best verified submission combines the ZhuRunda CC0 frontier with shorter programs from Ishan Karnick's Apache-2.0 frontier dataset (version 1300, December 9, 2026), then incorporates two one-instruction improvements published in GoodPJW's Apache-2.0 deep-rebuild notebook output. It passed full replay validation across all 1,000 puzzles and received an official Kaggle public score of **124,842 instructions**, improving our previous verified score of 124,908 by 66 instructions. The generated file is `artifacts/merged-goodpjw-latest.csv`; source attribution and license notes are in [THIRD_PARTY.md](THIRD_PARTY.md).

### Public frontier audit (December 9, 2026)

We continued checking newer public portfolios against the 124,842-step submission. Independent exact replay and per-puzzle merging of the Ozertuu v193 portfolio, Su-YongAn v1 (125,303), OpenAmer v2 (125,229), Fire_Fir v1 (125,235), Alex Chilton's Rudolph v778 (124,844), DeepIOS v1 (124,849), Kindasomethin's exact 124,906 checkpoint, and AlekseiProvorov's Cut & Regrow v33 (124,847) did not select any shorter programs. Their combined merge also remained at 124,842. No new submission was sent because none of these candidates could improve the official score.

Some Kaggle datasets cited by recent notebooks returned HTTP 403 through KaggleHub in this environment; their outputs were not evaluated. All locally downloaded candidate files remain in ignored `artifacts/public_sources/` for reproducibility and are not committed.

### Project work (December 9, 2026)

The project began with its independently implemented solver and submission validator. It introduced shared arithmetic chains, randomized solver validation, signed-digit target construction, and the first Kaggle submission. The public frontier audit and the verified 124,842 public score are described above; this score uses credited public portfolios and is separate from the authorial results in the table.

### Project work (December 10, 2026)

Work focused on adaptive radix synthesis, reusable constants, exact factor-aware construction, dead-code pruning, seeded search, and target ordering. These changes established the first series of authorial solver improvements. Commit history records the day’s implementation and benchmark updates.

### Project work (December 11, 2026)

The solver added dynamic target schedules, shared target-producer cones, and broader expression-derived factor search. The repository also clarified the distinction between public-portfolio and authorial scores. See the [commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-11&until=2026-12-12) for the day’s changes.

### Project work (December 12, 2026)

Work expanded radix search through base 256, reverse-expression anchors, expression-valued offsets, and value-DAG compaction. Search workers were parallelized and tuned; checkpoint documentation records the progress and limits of the offset experiments. See the [commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-12&until=2026-12-13).

### Project work (December 13, 2026)

The solver added value-DAG producer rewrites, two-step helper recipes, bounded native beam search, MILP candidate-graph unions, approximate-product routes, and shared internal rewrites. Experiments also recorded stopped or neutral runs, with bounded search limits adjusted for practical execution. See the [experiment table](#authorial-experiment-results) for full-candidate score milestones and the [commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-13&until=2026-12-14) for the daily implementation record.

### Project work (December 14, 2026)

Native beam-search batches, target-order follow-ups, shared scaled differences, and checkpointed native search produced successive authorial improvements. Parent-diverse search and graph recombination then brought the candidate to 235,658 instructions. See the experiment table above for measured score-changing runs and the [commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-14&until=2026-12-15).

### Project work (December 15, 2026)

The full MILP graph-union sweep and shared target-difference search brought the authorial candidate to 235,500. Two fresh native-beam batches then saved 7 and 8 instructions, reaching **235,485**, replay-validated across all 1,000 puzzles. The earlier 24-puzzle ten-second MILP and 40-puzzle residual-32 route samples found no gains. Details and reproduction steps are linked in the table above and [research plan](docs/authorial-solver-plan.md).
