# Santa 2026 — The Elf Calculator

An independent, reproducible solver for [Kaggle's Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026). The competition is hosted by Kaggle and sponsored by Google LLC. This repository is a community project; it is not an official Google or Kaggle product and is not endorsed by either organization.

## Competition

The challenge is to write short arithmetic programs that produce every target in each puzzle. Each program runs on a 48-register calculator with `+`, `-`, `*`, and exact `/` operations. The competition score is the total instruction count across 1,000 scored puzzles, so lower is better.

See the [official competition page](https://www.kaggle.com/competitions/santa-2026) for the current rules, data, timeline, and submission requirements.

## Results

The latest **authorial** candidate uses no public solution rows and totals **227,813 instructions** across all 1,000 scored puzzles. Bounded instruction-window repair and a follow-up search over locally generated producer graphs reduced the validated 228,425-instruction `main` checkpoint by 612. It remains **102,971 above** the 124,842 reference. This is a locally replay-validated candidate result, not a Kaggle submission score.

The best submitted public-portfolio solution received a Kaggle public score of **124,842**. A newer, locally replay-validated public portfolio candidate now totals **124,156** after merging the December 21 Ishan Karnick v2271 frontier; it saves 686 instructions across 335 puzzles and has not yet been submitted to Kaggle. See the [experiment report](docs/public-frontier-v2271-results.md). It uses credited third-party solutions and does not meet the independent-authorial objective.

### Authorial experiment results

The table records selected experiments that changed or evaluated a fully validated 1,000-puzzle candidate, dated against the corresponding commit history. Work began on December 9 with the solver and validator foundation; the first full scored-set authorial results were recorded on December 10. The repository has commits on every day from December 9 through December 17, 2026. Suffixes such as `20261215`, `20261216`, and `20261224` identify search seeds, not experiment dates. Historical CSV artifacts are not retained in the repository. The linked research plan documents methods and reproduction.
| Date recorded | Experiment | Instructions | Saved | Details |
|---|---|---:|---:|---|
| Dec 10, 2026 | Base-128 authorial synthesis | 368,703 → **317,754** | 50,949 | [Method and reproduction](docs/authorial-solver-plan.md#radix-and-reverse-anchor-history) |
| Dec 10, 2026 | Radix, factor search, and register retention | 317,754 → **276,942** | 40,812 | [Method and reproduction](docs/authorial-solver-plan.md#radix-and-reverse-anchor-history) |
| Dec 11, 2026 | Dynamic scheduling, shared target cones, and expanded radix | 276,942 → **270,788** | 6,154 | [Method and reproduction](docs/authorial-solver-plan.md#radix-and-reverse-anchor-history) |
| Dec 12, 2026 | Radix bases and factorization | 270,788 → 268,704 | 2,084 | [Method and reproduction](docs/authorial-solver-plan.md#radix-bases-and-factorization) |
| Dec 12, 2026 | Hard-target schedule | 268,704 → 266,290 | 2,414 | [Method and reproduction](docs/authorial-solver-plan.md#hard-target-schedule) |
| Dec 12, 2026 | Reverse-anchor construction | 266,290 → 266,283 | 7 | [Method and reproduction](docs/authorial-solver-plan.md#reverse-anchor-construction) |
| Dec 12–13, 2026 | Value-DAG compaction | 266,283 → 263,619 | 2,664 | [Method and reproduction](docs/authorial-solver-plan.md#value-dag-compaction) |
| Dec 13, 2026 | Direct target-producer rewrites | 263,619 → 263,391 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#direct-target-producer-rewrites) |
| Dec 13, 2026 | Two-step target recipes | 263,391 → 263,139 | 252 | [Method and reproduction](docs/authorial-solver-plan.md#bounded-two-step-target-recipes) |
| Dec 13, 2026 | Candidate-graph union and native search | 263,066 → 261,426 | 1,640 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Dec 12–13, 2026 | Expression-factor offsets | 261,426 → 261,383 | 43 | [Method and reproduction](docs/authorial-solver-plan.md#expression-factor-offsets) |
| Dec 13, 2026 | Shared approximate-product routes | 261,383 → 259,076 | 2,307 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 13, 2026 | Shared internal producer rewrites | 259,076 → 256,633 | 2,443 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-internal-producer-rewrites) |
| Dec 13–14, 2026 | Expanded product-route search | 256,633 → 252,024 | 4,609 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 13–14, 2026 | Expanded product-route catalog | 252,024 → 251,471 | 553 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-approximate-product-routes) |
| Dec 13–14, 2026 | Eighteen native beam-search batches | 251,471 → 246,733 | 4,738 | [Method and reproduction](docs/authorial-solver-plan.md#native-beam-continuation-on-fresh-random-samples) |
| Dec 14, 2026 | Native-search follow-up batches | 246,733 → 242,441 | 4,292 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-target-order-search) |
| Dec 14, 2026 | Shared scaled-difference search | 242,438 → 242,210 | 228 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-scaled-differences) |
| Dec 15, 2026 | Checkpointed native search | 242,210 → 242,182 | 28 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-checkpointed-native-search) |
| Dec 15, 2026 | Initial authorial graph union | 241,782 → 237,436 | 4,346 | [Method and reproduction](docs/authorial-solver-plan.md#initial-authorial-graph-union) |
| Dec 15, 2026 | Expanded authorial source catalog | 237,436 → 237,191 | 245 | [Method and reproduction](docs/authorial-solver-plan.md#expanded-authorial-source-catalog) |
| Dec 15, 2026 | Parent-diverse native beam continuation | 237,191 → 235,659 | 1,532 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-parent-diverse-native-beam-continuation) |
| Dec 15, 2026 | Follow-up graph recombination | 235,659 → 235,658 | 1 | [Method and reproduction](docs/authorial-solver-plan.md#follow-up-graph-recombination) |
| Dec 15, 2026 | Full MILP graph-union sweep | 235,657 → 235,510 | 147 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-full-milp-graph-union-sweep) |
| Dec 15, 2026 | Shared target differences | 235,510 → **235,500** | 10 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-target-differences) |
| Dec 15, 2026 (seed 20261215) | Native beam continuation, round 1 | 235,500 → 235,493 | 7 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-fresh-native-beam-continuation) |
| Dec 15, 2026 (seed 20261216) | Native beam continuation, round 2 | 235,493 → **235,485** | 8 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-fresh-native-beam-continuation) |
| Dec 15, 2026 (seed 20261224) | Descending-order winner follow-up | 235,485 → **235,484** | 1 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-fresh-native-beam-continuation) |
| Dec 15, 2026 (seeds 20261235–20261243) | Shared-DAG cost and high-budget beam continuation | 235,484 → **235,041** | 443 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-shared-dag-cost-and-high-budget-beam-continuation) |
| Dec 15, 2026 (seeds 20261244–20261248) | Parallel native-search follow-ups | 235,041 → 235,024 | 17 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-parallel-native-search-coverage) |
| Dec 15, 2026 (seeds 20261249–20261254) | Checkpointed parallel native search | 235,024 → **234,970** | 54 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-checkpointed-parallel-native-search) |
| Dec 15, 2026 (seeds 20261255–20261261) | Native beam and local DAG continuation | 234,970 → **234,544** | 426 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-native-beam-and-dag-continuation) |
| Dec 16, 2026 (seed 20261274) | Full authorial DAG-MILP rewrite sweep | 233,965 → **233,024** | 941 | [Method and reproduction](docs/authorial-solver-plan.md#evaluated-experiment-full-authorial-dag-milp-rewrite-sweep) |
| Dec 16, 2026 | Native reverse-search continuation and sampled sweeps | 233,024 → **232,092** | 932 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Full scored-set native beam sweep | 232,092 → **229,953** | 2,139 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Higher-budget follow-up on 115 improved puzzles | 229,953 → **229,262** | 691 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Random-order follow-up on 32 puzzles | 229,262 → 229,256 | 6 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Wider-beam full scored-set sweep | 229,256 → **229,172** | 84 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | High-cost native follow-up (160 puzzles) | 229,172 → **229,172** | 0 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination on 64 high-cost puzzles | 229,172 → **229,157** | 15 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination on the next 64 puzzles | 229,157 → **229,127** | 30 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Shared target-difference follow-up (120 puzzles) | 229,127 → **229,120** | 7 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Shared product-route follow-up (120 puzzles) | 229,120 → 229,118 | 2 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Scaled-difference hard-puzzle ablation (80 puzzles) | 229,118 → 229,118 | 0 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination (cost ranks 129–192) | 229,118 → **229,093** | 25 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination (cost ranks 193–256) | 229,093 → **229,072** | 21 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination (cost ranks 257–320) | 229,072 → **229,070** | 2 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Authorial DAG recombination (cost ranks 321–384) | 229,070 → **229,070** | 0 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Structure-ranked authorial DAG recombination (32 puzzles) | 229,070 → **229,067** | 3 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Cost-weighted structural recombination (32 puzzles) | 229,064 → **229,062** | 2 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 16, 2026 | Bounded exact register-state BFS (11 puzzles) | 229,062 → **229,062** | 0 | [Method and reproduction](docs/authorial-solver-plan.md#bounded-exact-register-state-search) |
| Dec 16, 2026 | Fresh forward target-guided beam pilot (2 puzzles) | 229,062 → **229,062** | 0 | [Method and results](docs/authorial-solver-plan.md#fresh-forward-target-guided-beam-pilot) |
| Dec 16, 2026 | Live-range topological schedule beam (7/10 puzzles completed) | 229,062 → **229,054** | 8 | [Method and reproduction](docs/authorial-live-range-scheduler.md) |
| Dec 16, 2026 | Shared-value lookahead census (4 puzzles) | 229,054 → **229,054** | 0 | [Method and results](docs/authorial-shared-value-lookahead.md#bounded-opportunity-census) |
| Dec 16, 2026 | Live-range beam continuation (2-puzzle paired ablation) | 229,054 → **229,043** | 11 | [Method and reproduction](docs/authorial-live-range-continuation.md) |
| Dec 16, 2026 | Bounded distributive DAG factoring (12 puzzles) | 229,054 → **229,054** | 0 | [Method and reproduction](docs/authorial-algebraic-factoring.md) |
| Dec 16, 2026 | Opportunity-ranked distributive factoring (8 puzzles) | 229,043 → **229,041** | 2 | [Method and reproduction](docs/authorial-algebraic-factoring.md#opportunity-ranked-sweep) |
| Dec 16, 2026 | Indexed reverse quotient-lift pilot (3 puzzles) | 229,041 → **229,041** | 0 | [Method and results](docs/authorial-indexed-reverse-lift.md) |
| Dec 16, 2026 | Complementarity-ranked DAG recombination (8 puzzles) | 229,067 → **229,064** | 3 | [Method and reproduction](docs/authorial-solver-plan.md#december-16-native-search-continuation) |
| Dec 17, 2026 | Register-pressure ranked schedule beam (41 puzzle evaluations) | 229,041 → **228,425** | 616 | [Method and reproduction](docs/authorial-register-pressure-recompute-plan.md#ranked-schedule-beam-results) |
| Dec 17, 2026 | Bounded authorial instruction-window repair | 228,311 → **227,887** | 424 | [Method and reproduction](docs/authorial-window-repair-plan.md#implementation-and-verification) |
| Dec 17, 2026 | Window-repair continuation with a higher rewrite cap | 227,887 → **227,828** | 59 | [Method and reproduction](docs/authorial-window-repair-plan.md#rewrite-cap-continuation) |
| Dec 17, 2026 | Local DAG complementarity census follow-up | 227,828 → **227,813** | 15 | [Method and reproduction](docs/authorial-repair-dag-complementarity-plan.md#two-case-census-follow-up) |

### Verified public portfolio merge

The project also supports selecting the shortest independently replayed program per puzzle from public portfolios. The December 4, 2026 snapshot of Asterios Panoras's Apache-2.0 dataset produced **125,213 instructions** across all 1,000 scored puzzles when merged with the local baseline. Every selected program passed this repository's simulator and submission validator. The downloaded portfolio and generated CSV remain local under ignored `artifacts/`; attribution and license details are in [THIRD_PARTY.md](THIRD_PARTY.md). This score is a locally calculated instruction total; submit the artifact to Kaggle to obtain a Kaggle score.

The best verified submission combines the ZhuRunda CC0 frontier with shorter programs from Ishan Karnick's Apache-2.0 frontier dataset (version 1300, December 9, 2026), then incorporates two one-instruction improvements published in GoodPJW's Apache-2.0 deep-rebuild notebook output. It passed full replay validation across all 1,000 puzzles and received an official Kaggle public score of **124,842 instructions**, improving our previous verified score of 124,908 by 66 instructions. The generated file is `artifacts/merged-goodpjw-latest.csv`; source attribution and license notes are in [THIRD_PARTY.md](THIRD_PARTY.md).

### Public frontier audit (December 9, 2026)

We continued checking newer public portfolios against the 124,842-step submission. Independent exact replay and per-puzzle merging of the Ozertuu v193 portfolio, Su-YongAn v1 (125,303), OpenAmer v2 (125,229), Fire_Fir v1 (125,235), Alex Chilton's Rudolph v778 (124,844), DeepIOS v1 (124,849), Kindasomethin's exact 124,906 checkpoint, and AlekseiProvorov's Cut & Regrow v33 (124,847) did not select any shorter programs. Their combined merge also remained at 124,842. No new submission was sent because none of these candidates could improve the official score.

Some Kaggle datasets cited by recent notebooks returned HTTP 403 through KaggleHub in this environment; their outputs were not evaluated. All locally downloaded candidate files remain in ignored `artifacts/public_sources/` for reproducibility and are not committed.

### Project work (December 9, 2026)

The project began with its independently implemented solver and submission validator. It introduced shared arithmetic chains, randomized solver validation, signed-digit target construction, and the first Kaggle submission. The public frontier audit and verified 124,842 public score are described above; that portfolio score is separate from the authorial results in the table. See the [December 9 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-09&until=2026-12-10).

### Project work (December 10, 2026)

Work focused on adaptive and balanced radix synthesis, reusable constant bases, factor-aware construction, dead-code pruning, seeded search, and target scheduling. See the [December 10 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-10&until=2026-12-11).

### Project work (December 11, 2026)

The solver added dynamic target schedules, shared target-producer cones, persistent expression search, and broader expression-derived factor search. The repository also clarified the separation between authorial and public-portfolio scores. See the [December 11 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-11&until=2026-12-12).

### Project work (December 12, 2026)

Work expanded radix search through base 256, added reverse-expression anchors and expression-valued offsets, and introduced value-DAG compaction with parallel scored search. Checkpoint documentation records the progress and limits of the offset experiments. See the [December 12 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-12&until=2026-12-13).

### Project work (December 13, 2026)

The solver added pressure-aware DAG scheduling, producer rewrites, two-step target recipes, bounded native beam search, and MILP candidate-graph unions. Later experiments compared approximate-product routes, internal rewrites, and bounded follow-up searches, recording completed, neutral, and stopped runs. See the [December 13 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-13&until=2026-12-14).

### Project work (December 14, 2026)

Native-search batches and follow-ups, shared scaled differences, and initial graph-union experiments improved the authorial candidate. See the experiment table for dated full-candidate results and the [December 14 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-14&until=2026-12-15).
### Project work (December 15, 2026)

Checkpointed native search, parent-diverse beam continuation, and graph recombination continued the authorial search. The full MILP graph-union sweep and shared target-difference search brought the candidate to 235,500. Three native-beam follow-ups reached 235,484. Shared-DAG cost accounting and nine high-budget batches saved 443 instructions, reaching 235,041. Parallel coverage and checkpointed parallel search reached 234,970. Further native-beam batches and local DAG recombination saved 426, reaching **234,544**, replay-validated across all 1,000 puzzles. Details and reproduction steps are linked in the table above and [research plan](docs/authorial-solver-plan.md).

### Project work (December 16, 2026)

Experiment dates in the results table and progress log were reconciled with the corresponding daily commit history. Nine 64-puzzle authorial graph-rewrite pilots were followed by a full 1,000-puzzle DAG-MILP sweep; the validated candidate totals **233,024**, with the full sweep saving 941 instructions. This remains above the 124,842 reference and is not a Kaggle score. See the [December 16 commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-16&until=2026-12-17).
