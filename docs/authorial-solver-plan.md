# Authorial Solver Research and Plan

## Meet-in-the-middle target-chain pilot

The initial design proposed expanding a forward value frontier from puzzle
starts and a reverse predecessor frontier from each target, then joining on
an exact value intersection. Existing native search already performs
target-to-anchor reverse traversal, so the experiment was restricted to a
two-puzzle, four-target pilot with depth one on each side and frontier cap 16
to test whether a direct meeting appeared before implementing integration.
It found zero intersections, zero routes, and zero wins. The baseline and
output both validated at **229,062** across all 1,000 puzzles. No generated
program or code from public solutions was used.

The prototype was removed after review identified an unresolved correctness
requirement: forward states must preserve the complete dependency DAG when an
operation uses two derived operands, and a joined chain must be exactly
replayed to its target before it can be offered to the incumbent DAG
optimizer. The depth-one pilot provided no evidence to justify increasing
the frontier budget before those invariants can be implemented and tested.
This is a neutral research result, not a new authorial candidate.

## Objective

Build a deterministic, independently implemented solver for Santa 2026 that produces a complete valid submission below the 124,842-instruction reference. The final candidate must be synthesized by this solver and must not be a row-wise merge of public portfolios. Public material may inform algorithm design and benchmarking, but its program rows are not candidate inputs to the authorial run.

## Daily progress log

### December 9, 2026

- Initialized the Santa 2026 solver and submission validator, with reusable arithmetic chains and randomized validation.
- Added signed-digit construction and documented the first competition submission and public-frontier audit.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-09&until=2026-12-10).

### December 10, 2026

- Recorded the first full scored-set authorial results: base-128 synthesis reduced the validated total from 368,703 to **317,754** instructions. Continued radix, factor-search, and register-retention improvements brought that day's checkpoint to **276,942**.
- Added adaptive radix synthesis, reusable constant bases, factor-aware construction, and dead-code pruning.
- Expanded seeded synthesis and target scheduling, recording the authorial benchmark progression in commit documentation.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-10&until=2026-12-11).

### December 11, 2026

- Expanded exact and expression-derived factor search and added shared target-producer cone selection.
- Compared dynamic target schedules and documented the separation between authorial and public-portfolio scores.
- Dynamic scheduling, shared target-cone selection, and expanded radix search reduced the validated candidate from 276,942 to **270,788** instructions.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-11&until=2026-12-12).

### December 12, 2026

- Expanded radix search through base 256 and added reverse-expression anchors and expression-valued offsets.
- Added value-DAG compaction and parallel scored searches; checkpoint notes record the partially completed offset sweep.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-12&until=2026-12-13).

### December 13, 2026

- Added value-DAG producer rewrites, two-step target recipes, native beam search, and MILP candidate-graph unions.
- Evaluated shared approximate-product routes, internal producer rewrites, and bounded follow-up searches, documenting completed, neutral, and stopped runs.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-13&until=2026-12-14).

### December 14, 2026

- Native-search batches and follow-ups, shared scaled differences, and graph-union experiments improved the authorial candidate.
- Initial graph-union experiments further reduced the full-candidate total. Per-experiment totals and details are in the README table.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-14&until=2026-12-15).

### December 15, 2026

- Checkpointed native search, parent-diverse beam continuation, and graph recombination continued from the December 14 candidate; the latter two reduced the full score from 237,191 to 235,658.
- A full MILP graph-union sweep reduced the validated authorial candidate from 235,657 to 235,510 instructions, saving 147.
- A new shared target-difference operator reduced it by 10 more instructions across seven puzzles, reaching 235,500. The complete candidate passed validation across all 1,000 puzzles.
- Three native-beam follow-ups saved 7, 8, and 1 instructions, reaching **235,484**; full replay validation passed all 1,000 puzzles. Their artifact suffixes (`seed20261215`, `seed20261216`, and `seed20261224`) are random-search seeds, not execution dates; these runs are recorded here under their December 15 execution/commit date.
- Shared-DAG cone cost accounting and nine high-budget native-beam batches saved another 443 instructions, reaching **235,041**. The final candidate replayed all 1,000 puzzles successfully. Seeds `20261235`–`20261243` are deterministic search seeds, not dates.
- Parallel native-search pilots and focused follow-ups saved 17 more instructions, reaching 235,024. Checkpointed parallel follow-ups then saved 54 instructions, reaching **234,970**. This remains 110,128 above the reference; seeds are deterministic search seeds, not dates.
- New native-beam samples, a local candidate-DAG recombination pilot, and a hard-slice follow-up saved a further 426 instructions, reaching **234,544**. A deeper top-eight beam sweep and a product-sum route pilot were neutral. The best candidate remains 109,702 above the reference; see the continuation section for exact configurations.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-15&until=2026-12-16).

### December 16, 2026

- Nine 64-puzzle candidate-graph rewrite pilots advanced the authorial baseline to 233,965. A full 1,000-puzzle DAG-MILP rewrite sweep then saved 941 instructions; exact validation confirmed **233,024** total. The candidate remains 108,182 above the reference and does not meet the objective.
- Ten-second MILP, residual-32 route, input-profile, short multi-order, random schedule, and positional-radix fallback ablations found no gains on the scored samples. A wider random native sample and an oversized anchor search exceeded their practical CPU budgets and were stopped without accepting candidates.
- A fresh search against the 233,024 checkpoint tested native reverse search on six cases (zero wins), two-product sums on the 24 highest-cost cases (routes on two cases, zero wins), and scaled differences on the 32 highest-cost cases (zero routes). A relaxed shared-difference miner found 519 eligible puzzles, but its top estimated-saving cases included programs of only 100–400 instructions; the first exact synthesis did not improve, and the wider MILP pilot was stopped before a full sample completed. A fresh offset ablation for the 12 hardest puzzles was also stopped after its six workers used more than 90 seconds each without finishing a first candidate. All canceled outputs retained and independently validated the 233,024 baseline; no experiment changed the current checkpoint. The next search should start with cost-aware screening before expensive DAG or expression search.
- A two-round graph rewrite on the four highest-cost puzzles found no wins in 34.25 seconds. A fresh native beam run with a deterministic randomized target order also found no wins on four hard and four seeded-random puzzles in 44.57 seconds. A depth-20 reverse search with 384 anchors exhausted its one-million-expansion budget at the first layer; a five-million budget with 32 lift anchors took 100.58 seconds on one hard puzzle and found no shorter program. Reducing the lift-anchor set to eight found reverse paths for the targets, but the compiled candidate was still longer than the 539-instruction incumbent (254 instructions worse) after 61.48 seconds. These runs preserve the 233,024 validated full candidate and show that search-path count alone is not a useful selection metric; full-program cost must remain the acceptance criterion.
- A native reverse-search regression added the inverse of exact division while bounding predecessors by the original target. Six Rust tests passed. A controlled comparison on ten puzzles found 13 extra instructions of savings over the previous binary. Follow-up native search and full scored-set runs reduced the authorial candidate from 233,024 to **229,256**, saving 3,768 in total while still remaining 104,414 above the reference. The exact run progression and configurations are documented below.
- The Python test suite passed all 123 tests, and the native Rust suite passed all six tests. See the experiment sections below for configurations and reproduction commands.
- See the [daily commit history](https://github.com/LuisTabile/santa-2026/commits/main/?since=2026-12-16&until=2026-12-17).

The documented commit history spans December 9–16, 2026, with commits on every date in that interval. Record later experiment outcomes under the date supported by both the run and commit history. Search seed values in artifact names must not be used as dates.

## Competition model

Each puzzle is a bounded straight-line program problem with 48 mutable registers, positive integer values no greater than the puzzle limit, exact `+`, `-`, `*`, `/`, and a requirement to hit every listed target. The objective sums instruction counts across all 1,000 puzzles. The local reference simulator is the source of truth for candidate validity.

## Research findings

- Kaggle's competition description frames the task as short arithmetic programs from small starting values, with an exact total-instruction metric. See [the official competition overview](https://www.kaggle.com/competitions/santa-2026/overview).
- The current deterministic solver encodes each target independently in binary/signed-window form, then tries one-step arithmetic relations and products/offsets with already cached values. It processes targets in ascending numeric order. This is reproducible but can miss useful non-target intermediates and dependencies where a larger target is a useful parent for a smaller target.
- Addition-chain literature supports binary/window constructions as cheap upper bounds and branch-and-bound or bounded search for short chains. See [Efficient Generation of Minimal Length Addition Chains](https://epubs.siam.org/doi/abs/10.1137/S0097539795295663) and [An Efficient Multicore Algorithm for Minimal Length Addition Chains](https://www.mdpi.com/2073-431X/8/1/23). The competition is harder than a classical addition-chain problem because it has multiple starts, four arithmetic operations, bounded intermediate values, register reuse, and a set of targets.
- Recent competition writeups describe value-set exploration, local cone rebuilds, portfolio unions, and solver-driven recombination. This project will implement its own search and synthesis pipeline rather than copy public programs or submit a merged portfolio.
- Recent public Kaggle experiments also report gains from backward frontier search and dictionaries of short expressions. These motivate bounded reverse search and reusable small constants here; this repository does not import their program rows or implementation code. See the [backward frontier rewrite notebook](https://www.kaggle.com/code/avazaku/elf-calc-backward-frontier-rewrite) and the [wider dictionary notebook](https://www.kaggle.com/code/konbu17/santa-2026-wider-dictionary-portfolio-163k).
- A public collaboration report describes local CPU search around groups of existing values and acyclic graph selection with shared helpers. This motivated testing parent-lineage diversity in the local puzzle beam; only the high-level search idea was consulted, not its code or puzzle programs. See the [solver experiment notes](https://github.com/Hansen0223/Santa_2026/blob/main/collaboration/methods.md).
- A public method summary describes retaining several unresolved target residuals and searching quotient/difference relations between them. This motivated an independently written shared target-difference route miner. No public implementation or program rows were used. See the [high-level method notes](https://github.com/Hansen0223/Santa_2026/blob/main/generative/NOTICE.md).


## Evaluated experiment: fresh native-beam continuation

Two follow-up batches resumed the 235,500 fully validated authorial candidate with a fresh seeded sample policy. Both used the local native solver with width 256, depth 8, 256 seeds, 512 anchors, one million expansions, ascending target order, puzzle beam 8, and parent-diverse retention. No public program rows were used.

The first batch selected four highest-cost and four seeded-random puzzles. It improved `scored_0737` from 140 to 136 and `scored_0911` from 109 to 106, saving seven instructions in 336.77 seconds. The fallback-preserving output validated across all 1,000 puzzles at **235,493**.

The second batch used the next four highest-cost cases plus four independently seeded random cases and a 180-second per-case timeout. One puzzle improved: `scored_0495` went from 146 to 138. It saved eight instructions in 424.04 seconds, and the complete output validated at **235,485**.

Reproduce the batches with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-shared-difference-full-seed20261331.csv --output artifacts/authorial-native-freshcost-pilot-seed20261215.csv --seed 20261215 --hard-count 4 --hard-offset 0 --random-count 4 --width 256 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 600
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-freshcost-pilot-seed20261215.csv
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-freshcost-pilot-seed20261215.csv --output artifacts/authorial-native-freshcost-pilot-seed20261216.csv --seed 20261216 --hard-count 4 --hard-offset 4 --random-count 4 --width 256 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 180
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-freshcost-pilot-seed20261216.csv
```

### Follow-up beam ablations

Two rounds of four hard and four seeded-random puzzles saved 15 instructions at 235,485. A descending-order beam-4 follow-up on three winners and one hard control saved one more instruction on `scored_0911`, taking the complete validated candidate to **235,484**. A dependency-aware greedy target order, six order/beam combinations, and a restricted independent-target profile produced no additional gains. A larger random run and a high-budget winner retry were stopped after individual solver processes consumed their CPU budget without completing; their partial results did not alter the retained candidate. Only locally generated programs were used.

## Evaluated experiment: shared-DAG cost and high-budget beam continuation

The reverse-path cost estimator previously summed marginal costs for each
anchor expression independently. That can charge the same inactive global
ancestor more than once when two anchors share a producer. The catalog now
wires global producer dependencies after all DAG nodes have been loaded,
including valid forward node-ID references. Path ranking traverses the union
of anchor, residue, and terminal expression cones, charging each inactive
global or local expression once; already-active global nodes remain free.
Unit coverage checks shared-ancestor deduplication and late dependency wiring.

The batches used width 256, depth 8, 256 seeds, 512 anchors, one million
expansions, candidate slack 3, candidate limit 16, ascending target order,
puzzle beam 8, parent-diverse retention, and a 60-second per-puzzle timeout.
Seed `20261235` selected four hard puzzles and four random puzzles. Seeds
`20261236`–`20261239` used four hard and four random puzzles; seeds
`20261240`–`20261243` used one hard and seven random puzzles.

| Seed | Candidate instructions | Saved | Notable strict improvements |
|---:|---:|---:|---|
| 20261235 | 235,484 → 235,351 | 133 | `scored_0545` 181→138; `scored_0758` 179→128; `scored_0894` 179→140 |
| 20261236 | 235,351 → 235,333 | 18 | `scored_0395` 123→105 |
| 20261237 | 235,333 → 235,248 | 85 | `scored_0782` 269→186; `scored_0367` 145→143 |
| 20261238 | 235,248 → 235,223 | 25 | `scored_0517` 279→255; `scored_0525` 139→138 |
| 20261239 | 235,223 → 235,222 | 1 | `scored_0787` 127→126 |
| 20261240 | 235,222 → 235,217 | 5 | `scored_0718` 163→160; `scored_0337` 145→143 |
| 20261241 | 235,217 → 235,183 | 34 | `scored_0099` 275→242; `scored_0943` 106→105 |
| 20261242 | 235,183 → 235,103 | 80 | `scored_0273` 323→287; `scored_0587` 232→188 |
| 20261243 | 235,103 → **235,041** | 62 | Five puzzles improved, including `scored_0618` 160→123 and `scored_0256` 122→105 |

The 1,000-row candidate passed independent exact replay at **235,041**
instructions, 110,199 above the 124,842 reference. The full Python test suite
passed 118 tests, and all four native Rust tests passed. The objective remains
open. CSV artifacts remain local under ignored `artifacts/` and are not
committed.

Reproduce each batch by using the preceding validated candidate as `--baseline`
and changing the output path, hard offset, random count, and seed. For example:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-cost-cone-seed20261242.csv --output artifacts/authorial-native-beam-cost-cone-seed20261243.csv --seed 20261243 --hard-count 1 --hard-offset 36 --random-count 7 --width 256 --depth 8 --seeds 256 --anchors 512 --lift-anchors 0 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 60
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-cost-cone-seed20261243.csv
```

## Evaluated experiment: parallel native-search coverage

The native pilot previously launched one independent puzzle subprocess at a
time. An optional `--workers` setting now runs separate puzzle searches
concurrently; its default remains one worker. Each result is still independently
parsed, simulated, and accepted only when strictly shorter than the incumbent.
Timeouts and failed searches retain the fallback program. A barrier-based test
confirms two independent puzzle processes can overlap, and the full suite passed
119 tests after this change.

The high-budget winner retry used width 512, depth 10, 512 seeds, 1,024 anchors,
five million expansions, candidate slack 5, candidate limit 32, both ascending
and descending target order, puzzle beams 8 and 16, and a 30-second timeout.
All eight puzzle/configuration combinations timed out or retained their
incumbents; the candidate stayed at 235,032.

| Seed | Sample and configuration | Candidate instructions | Result |
|---:|---|---:|---|
| 20261244 | One hard + seven random; standard high-budget settings | 235,041 → 235,041 | No strict wins |
| 20261245 | One hard + seven random; standard high-budget settings | 235,041 → 235,032 | Saved 9 (`scored_0895` −6, `scored_0717` −3) |
| 20261246 | Two prior winners; wider search and four order/beam combinations | 235,032 → 235,032 | Eight timed-out searches, no gain |
| 20261247 | One hard + 31 random; 8 workers, 20-second timeout | 235,032 → 235,027 | Saved 5 (`scored_0910` 44→39) |
| 20261248 | One hard + 47 random; 12 workers, 30-second timeout | 235,032 → 235,029 | Saved 3 (`scored_0019` 32→29) |

The seed-20261248 broad CSV was generated from the older 235,032 input. To
preserve the best checkpoint monotonically, that one-puzzle improvement was
rerun against the 235,027 candidate. The rebased, independently validated
output reached **235,024**. Thus the best candidate saves 17 instructions from
235,041 and remains 110,182 above the 124,842 reference. The broad parallel
pilot completed 48 cases in about 120 seconds of wall time; 47 searches timed
out without affecting the incumbent.

## Evaluated experiment: checkpointed parallel native search

The native solver can periodically compile complete fallback programs for the
unfinished target suffix. The Python runner evaluates every emitted checkpoint
even if that search later times out, replay-validates it, and retains only
strict improvements. The final unterminated output fragment from a killed
process is ignored; complete checkpoint lines remain subject to strict parsing
and exact replay.

| Seed | Sample and configuration | Candidate instructions | Result |
|---:|---|---:|---|
| 20261249 | Eight broad cases; 8 workers, 15-second timeout, checkpoint every 2 targets | 235,018 → 235,018 | No gains |
| 20261250 | One targeted hard puzzle; 60-second timeout, checkpoint every 8 targets | 235,018 → 235,018 | No gains |
| 20261253 | One hard + 15 random; 12 workers, 60-second timeout, checkpoint every 8 targets | 235,018 → 235,004 | Saved 14 across two puzzles |
| 20261254 | One hard + 15 random; same checkpointed configuration | 235,004 → 234,970 | Saved 34; independently replay-validated |

The seed-20261254 artifact was independently validated with
`python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-checkpoint-parallel-seed20261254.csv`:
all 1,000 programs passed, totaling **234,970 instructions**. This is 110,128
above the 124,842 reference. The CSV artifacts are generated locally and are
excluded from Git. The timeout checkpoint parser has regression coverage for
preserving complete lines while rejecting a truncated final line in strict
mode.

## Evaluated experiment: native-beam and DAG continuation

Searches continued from the replay-validated 234,970 checkpoint using only
locally synthesized programs. Each native candidate was replayed before
acceptance; each output retained the shorter of the incumbent and candidate.
The independent full-candidate validator confirmed the final 234,544 total.

| Seed / run | Sample and configuration | Candidate instructions | Result |
|---|---|---:|---|
| 20261255 | One hard + 31 random; width 64, orders ascending/descending, beams 2/4, 45-second timeout | 234,970 → 234,964 | Saved 6 on `scored_0408` |
| 20261256 | Hard offset 32 + 31 random; width 128, ascending/descending, beams 2/4, 60-second timeout | 234,964 → 234,886 | Saved 78 across five puzzles |
| 20261257 | Five prior winners; width 256, four target orders, beams 2/4/8, 90-second timeout | 234,886 → 234,878 | Saved 8 across four puzzles |
| 20261258 | Hard offset 16 + 63 random; width 64, ascending/balanced-radix-cost, beams 1/2/4 | 234,878 → 234,616 | Saved 262 across ten puzzles |
| 20261259 | Hard offset 80 + 39 random; width 64, two seeded-random orders plus ascending/balanced-radix-cost, beams 1/2 | 234,616 → 234,553 | Saved 63 across three puzzles |
| DAG recombination, seed 20261260 | Eight hard + 24 random; greedy union of local artifacts with two-step/internal rewrites and two producer-order restarts | 234,553 → 234,545 | Saved 8 on `scored_0269` |
| Hard slice, seed 20261261 | 32 hardest + 32 random; width 64, ascending/balanced-radix-cost, beams 1/2 | 234,545 → 234,544 | Saved 1 on `scored_0085` |
| Deep top-eight, seed 20261262 | Eight highest-cost cases; width 256, three target orders, beams 4/8/12, 180-second timeout | 234,544 → 234,544 | No strict wins after 671.64 seconds |
| Product-sum routes, seed 20261262 | Six route-eligible highest-cost cases; residual 1,024, 40 hubs, 16 routes per target | 234,544 → 234,544 | No strict wins |

The best file is `artifacts/authorial-native-beam-hard-slice-seed20261261.csv`.
Reproduce its final hard-slice step from the locally generated DAG candidate
with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-graph-union-followup-seed20261260.csv --output artifacts/authorial-native-beam-hard-slice-seed20261261.csv --seed 20261261 --hard-count 32 --hard-offset 0 --random-count 32 --width 64 --depth 7 --seeds 128 --anchors 256 --lift-anchors 0 --expansions 300000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending,balanced-radix-cost --puzzle-beams 1,2 --parent-diverse-beam --puzzle-timeout 45 --workers 16 --checkpoint-interval 8
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-hard-slice-seed20261261.csv
```

The full CSV passed exact validation for all 1,000 puzzles at **234,544**
instructions, 109,702 above the 124,842 reference. Wider/deeper native settings
did not improve the top eight in the tested budget, and the product-sum route
pilot was neutral. These outcomes are recorded to distinguish measured gains
from explored but unsuccessful paths. Generated CSV artifacts remain local
and are excluded from Git.

## Evaluated experiment: full authorial DAG-MILP rewrite sweep

Nine baseline-only candidate-graph pilots, each covering 64 scored puzzles,
continued the local authorial search through seeds `20261265`–`20261273`. The
resulting full candidate totaled 233,965 instructions. A final baseline-only
MILP pass processed all 1,000 puzzles with locally generated DAG rewrites,
bounded two-step target recipes, and internal rewrites. It saved 941
instructions and produced a **233,024**-instruction candidate. No public
solution rows were read. The artifact passed exact validation for all 1,000
programs; it remains 108,182 above the 124,842 reference.

Reproduce the full pass from the locally generated 233,965-instruction
candidate with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-milp-rewrite-seed20261273.csv --output artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --baseline-only --hard-count 1000 --random-count 0 --seed 20261274 --workers 12 --strategy milp --milp-time-limit 2 --two-step --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16 --two-step-anchor-limit 256 --producer-search-limit 4 --producer-order-restarts 2
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv
```

The full run took 5,580.69 seconds. Generated CSVs are stored locally under
`artifacts/` and excluded from Git.

Reproduce the strict improvement on top of the best candidate with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-parallel-seed20261247.csv --output artifacts/authorial-native-beam-parallel-seed20261248-rebased.csv --seed 20261248 --hard-count 1 --hard-offset 56 --random-count 0 --include-id scored_0019 --width 256 --depth 8 --seeds 256 --anchors 512 --lift-anchors 0 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 30 --workers 1
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-parallel-seed20261248-rebased.csv
```

Reproduce the final one-instruction improvement with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-freshcost-pilot-seed20261216.csv --output artifacts/authorial-native-winner-ablation-seed20261224.csv --seed 20261224 --hard-count 1 --hard-offset 999 --random-count 0 --include-id scored_0737 --include-id scored_0911 --include-id scored_0495 --width 128 --depth 8 --seeds 192 --anchors 384 --expansions 500000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending,descending --puzzle-beams 4 --parent-diverse-beam --puzzle-timeout 60
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-winner-ablation-seed20261224.csv
```

## December 16 native search continuation

The native reverse search now also inverts an exact division by considering
`current * anchor` as a bounded predecessor. Reverse paths may rise in value,
but every predecessor must remain below the original target and within the
puzzle limit. This enables paths such as `90 / 9 = 10; 10 * 32 = 320` while
keeping the bounded search finite. A regression verifies that a two-step path
can terminate at an existing anchor through this transition. A controlled
comparison against the prior binary on ten improved puzzles saved 13 more
instructions with the new transition; other gains in those runs came from the
existing native search.

Three sampled continuations reduced the 233,024 checkpoint to 232,092. The
full 1,000-puzzle native beam sweep then improved 115 programs and saved 2,139
instructions, reaching 229,953. Reproduce the sweep with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-random-coverage-seed20261291.csv --output artifacts/authorial-native-full-sweep-seed20261292.csv --hard-count 1 --hard-offset 1000 --random-count 1000 --seed 20261292 --width 96 --depth 8 --seeds 160 --anchors 256 --expansions 300000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 4 --parent-diverse-beam --puzzle-timeout 60 --workers 16
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-full-sweep-seed20261292.csv
```

A higher-budget follow-up on those 115 winners improved 70 and saved 691
instructions, producing 229,262. Its parameters were width 192, depth 10,
256 seeds, 512 anchors, 750,000 expansions, candidate slack 4, candidate
limit 20, puzzle beam 8, and a 120-second per-puzzle timeout. Two randomized
target orders on the 32 largest winners saved only six more instructions in
720.22 seconds (three puzzles); many runs hit their 90-second timeout. This
random-order profile is not worth scaling under the tested CPU budget.

The final 229,256-instruction candidate passed full validation across all
1,000 scored puzzles. It remains 104,414 instructions above the 124,842
reference, so the authorial objective is still open. Generated CSV artifacts
remain local under `artifacts/` and are excluded from Git.

A subsequent full-set wider-beam run used that candidate as its baseline and
reduced the total by 84 instructions to **229,172**. The run used width 128,
depth 9, 192 seeds, 384 anchors, 64 lift anchors, 500,000 expansions,
candidate slack 4, candidate limit 16, ascending target order, puzzle beam
8, parent-diverse retention, a 60-second per-puzzle timeout, and 16 workers.
Puzzles that timed out retained their incumbent. The resulting CSV passed
full replay validation across all 1,000 puzzles. Reproduce and validate it
with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-random-order-followup-seed20261294.csv --output artifacts/authorial-native-full-wider-beam-seed20261295.csv --hard-count 1 --hard-offset 1000 --random-count 1000 --seed 20261295 --width 128 --depth 9 --seeds 192 --anchors 384 --lift-anchors 64 --expansions 500000 --candidate-slack 4 --candidate-limit 16 --target-orders ascending --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 60 --workers 16
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-full-wider-beam-seed20261295.csv
```

This candidate is still 104,330 instructions above the 124,842 reference.
Generated CSV artifacts remain local under `artifacts/` and are excluded
from Git.

A high-cost follow-up then tested the 160 longest programs with three target
orders (ascending, descending, and deterministic randomized), width 192,
depth 10, 256 seeds, 512 anchors, 64 lift anchors, 750,000 expansions,
candidate slack 4, candidate limit 20, puzzle beam 8, parent-diverse
retention, a 45-second timeout, and 16 workers. It completed in 1,352.96
seconds with zero strict wins. The output retained the incumbent and passed
full validation at **229,172** across all 1,000 puzzles. This high-budget
ordering sweep was neutral, so the next search should change the candidate
construction or objective rather than scale the same settings. Reproduce it
with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-full-wider-beam-seed20261295.csv --output artifacts/authorial-native-hard-followup-seed20261296.csv --hard-count 160 --hard-offset 0 --random-count 0 --seed 20261296 --width 192 --depth 10 --seeds 256 --anchors 512 --lift-anchors 64 --expansions 750000 --candidate-slack 4 --candidate-limit 20 --target-orders ascending,descending,random-20261296 --puzzle-beams 8 --parent-diverse-beam --puzzle-timeout 45 --workers 16
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-hard-followup-seed20261296.csv
```

The neutral native follow-up was followed by an authorial candidate-graph
recombination pilot on the 64 longest programs. The source catalog consisted
of the current incumbent plus two locally generated DAG portfolios. MILP
selection used a four-second limit, two rewrite rounds, three producer-order
restarts, two-step target recipes, and bounded internal rewrites (256
anchors, 16 producers, search limit 6), with eight workers. The 64-puzzle
pilot saved 15 instructions on one puzzle, reducing the full candidate from
229,172 to **229,157**. The output passed full replay validation across all
1,000 puzzles. It remains 104,315 instructions above the reference. Reproduce
and validate it with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-native-full-wider-beam-seed20261295.csv --output artifacts/authorial-native-graph-union-hardpilot-seed20261297.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 0 --random-count 0 --seed 20261297 --producer-order-restarts 3 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 4 --two-step --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16 --two-step-anchor-limit 256 --producer-search-limit 6
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-graph-union-hardpilot-seed20261297.csv
```

Combined with the neutral 160-puzzle native follow-up, the best authorial
candidate remains **229,157**. Neither experiment used public solution rows.

A second graph-recombination pass tested the next 64 puzzles by incumbent
cost (positions 65–128). It used the same two locally generated DAG sources,
MILP selection with a three-second limit, two rewrite rounds, two
producer-order restarts, two-step target recipes, and internal rewrites
limited to 192 anchors and 12 producers. It improved four puzzles and saved
30 instructions, reducing the full validated candidate from 229,157 to
**229,127**. Full replay validation passed across all 1,000 puzzles. The
candidate remains 104,285 instructions above the 124,842 reference. Command
and validation:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-native-graph-union-hardpilot-seed20261297.csv --output artifacts/authorial-native-graph-union-midsample-seed20261298.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 64 --random-count 0 --seed 20261298 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-graph-union-midsample-seed20261298.csv
```

The two graph-recombination passes covered 128 highest-cost puzzles and
saved 45 instructions combined. Including the neutral wider native follow-up,
the latest locally validated authorial candidate is **229,127** instructions.

To explore a different shared structure, a stricter shared-target-difference
search then ranked puzzles with at least three targets compressible as a
small quotient of a target-pair difference. It considered 234 eligible
puzzles and synthesized the top 120 by estimated savings using residuals up
to 12, moduli of at least 64, up to eight moduli, and a 1.5-second MILP limit
with eight workers. Six puzzles improved, saving seven instructions. The
full candidate decreased from 229,127 to **229,120** and passed independent
replay validation across all 1,000 puzzles. It remains 104,278 above the
124,842 reference. Reproduce with:

```powershell
python scripts/run_shared_difference_pilot.py --baseline artifacts/authorial-native-graph-union-midsample-seed20261298.csv --output artifacts/authorial-shared-difference-followup-seed20261299.csv --limit 120 --workers 8 --milp-time-limit 1.5 --residual-limit 12 --minimum-modulus 64 --minimum-consumers 3 --modulus-limit 8
python -m santa_elf validate data/puzzles.csv artifacts/authorial-shared-difference-followup-seed20261299.csv
```

The current locally validated authorial candidate is **229,120**. No public
program rows were used in this run.

Two additional structure experiments started from that checkpoint. A
shared-product miner tested the top 120 of 503 eligible puzzles using a
residual cap of 96, multiplier limit 32, 20 hubs, six routes per target, and
a 1.5-second MILP limit. It improved two puzzles and saved two instructions,
reaching 229,118. A scaled-difference ablation then tested the 80 most
expensive puzzles, generating 25 routes but no shorter program; its fully
validated output remained 229,118. Both experiments used local target
structure and incumbent programs only.

The next 64 puzzles by incumbent cost (ranks 129–192) were then tested with
the same authorial graph-recombination method as the preceding bands: two
local DAG sources, three-second MILP selection, two rewrite rounds, two
producer-order restarts, two-step target recipes, and internal rewrites
bounded to 192 anchors and 12 producers. Four puzzles improved, saving 25
instructions, with the largest single reduction of 11 on `scored_0643`. The
full candidate passed replay validation at **229,093** across all 1,000
puzzles, remaining 104,251 above the 124,842 reference. Reproduction:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-shared-product-followup-seed20261300.csv --output artifacts/authorial-graph-union-nextband-seed20261302.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 128 --random-count 0 --seed 20261302 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-nextband-seed20261302.csv
```

The current authorial candidate is **229,093** instructions. The product and
scaled-difference results, including the neutral ablation, are listed in the
README experiment table.

A fourth candidate-graph pass tested cost ranks 193–256 with the same local
DAG sources and bounded MILP/rewrite settings. It improved two puzzles:
`scored_0265` by 14 instructions and `scored_0102` by seven, saving 21 total.
The complete candidate passed replay validation at **229,072** across all
1,000 puzzles. It remains 104,230 above the 124,842 reference. Reproduce and
validate with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-nextband-seed20261302.csv --output artifacts/authorial-graph-union-nextband2-seed20261303.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 192 --random-count 0 --seed 20261303 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-nextband2-seed20261303.csv
```

The four graph-recombination bands have covered cost ranks 1–256 and saved
101 instructions in total. The best authorial candidate is now
**229,072 instructions**; the target remains open.

A fifth pass covered incumbent cost ranks 257–320 using the same two local
DAG alternates and bounded MILP/rewrite configuration. Two puzzles improved
by one instruction each, saving two total. The output replay-validated at
**229,070** across all 1,000 puzzles and remains 104,228 above the reference.
Reproduce with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-nextband2-seed20261303.csv --output artifacts/authorial-graph-union-band257-320-seed20261304.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 256 --random-count 0 --seed 20261304 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-band257-320-seed20261304.csv
```

Across the five recombination bands (cost ranks 1–320), the search saved
103 instructions. The authorial objective remains open at **229,070**.

A sixth band covered ranks 321–384 with the same local graph catalog and
search configuration. None of the 64 puzzles improved; full replay
validation confirmed the incumbent total remains **229,070**. This neutral
result indicates that sorting by incumbent length alone is no longer a
useful way to allocate recombination CPU beyond rank 320. Reproduce with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-band257-320-seed20261304.csv --output artifacts/authorial-graph-union-band321-384-seed20261305.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 64 --hard-offset 320 --random-count 0 --seed 20261305 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-band321-384-seed20261305.csv
```

The first 320 cost-ranked puzzles still account for all 103 instructions
saved by this graph-recombination family; the next 64 saved none. Future
graph recombination should select cases by structural opportunity rather
than cost rank alone.

## Structure-ranked authorial recombination

To prioritize structural opportunity outside the top 384 cost-ranked
puzzles, a deterministic screening pass counted target-derived product routes
(residual cap 96, multiplier limit 32, hub limit 20, six routes per target)
and shared target-difference routes (residual cap 12, modulus at least 64,
three consumers, at most eight moduli). There were 485 eligible puzzles
outside the top 384. The 32 highest combined route-count cases were recombined
from the incumbent and two locally generated DAG portfolios. The pilot
improved three puzzles and saved three instructions, reaching **229,067**;
full replay validation passed for all 1,000 puzzles. This remains 104,225
above the 124,842 reference.

The graph pilot now accepts repeated `--include-id` arguments to run a
deterministic explicit sample. Unknown IDs are rejected and duplicate IDs are
deduplicated. Unit tests cover dataset ordering, deduplication, and invalid
IDs. Reproduce the structural sample and validate with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-band321-384-seed20261305.csv --output artifacts/authorial-graph-union-structural-pilot-seed20261306.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 1 --hard-offset 0 --random-count 0 --seed 20261306 --producer-order-restarts 2 --rewrite-rounds 2 --workers 8 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5 --include-id scored_0395 --include-id scored_0356 --include-id scored_0855 --include-id scored_0532 --include-id scored_0278 --include-id scored_0598 --include-id scored_0399 --include-id scored_0881 --include-id scored_0951 --include-id scored_0050 --include-id scored_0180 --include-id scored_0550 --include-id scored_0464 --include-id scored_0954 --include-id scored_0377 --include-id scored_0024 --include-id scored_0755 --include-id scored_0707 --include-id scored_0947 --include-id scored_0586 --include-id scored_0930 --include-id scored_0623 --include-id scored_0570 --include-id scored_0938 --include-id scored_0831 --include-id scored_0402 --include-id scored_0459 --include-id scored_0696 --include-id scored_0641 --include-id scored_0617 --include-id scored_0044 --include-id scored_0842
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-structural-pilot-seed20261306.csv
```

The current authorial candidate is **229,067**. The score remains far above
the strict objective, so further work should improve both route generation
and the structural ranking signal.

## Cost-weighted structural ranking

The first cost-weighted pilot ranked puzzles outside cost ranks 1–384 and
the previous 32-case structural sample by
`program_length * (product_route_count + shared_difference_route_count)`.
Its top 32 cases saved one instruction over the 229,067 sample baseline.
The search ran out of memory with eight process workers after 21 cases; the
preserved CSV replay-validated at 229,067. The remaining 11 cases were
rerun serially and found one strict win, yielding a full candidate of
**229,066**. This did not beat the then-current best of 229,064.

To test whether the candidate supplied complementary graphs, the same 32
puzzles were recombined using the 229,064 complementarity-ranked candidate
as baseline and the 229,066 cost-weighted candidate as an alternate source,
along with two existing local DAG portfolios. Four workers completed the
pilot in 311.42 seconds. Two puzzles improved and saved two instructions;
full replay validation confirmed **229,062** across all 1,000 puzzles. The
new candidate remains 104,220 instructions above the 124,842 reference.
Reproduce the final complementary-source pilot with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-complementarity-pilot-seed20261308.csv --output artifacts/authorial-graph-union-costweighted-complementarity-seed20261309.csv --alternate artifacts/authorial-graph-union-costweighted-pilot-seed20261307.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 1 --hard-offset 0 --random-count 0 --seed 20261309 --producer-order-restarts 2 --rewrite-rounds 2 --workers 4 --strategy milp --milp-time-limit 3 --two-step --internal-rewrites --internal-anchor-limit 192 --internal-producer-limit 12 --two-step-anchor-limit 192 --producer-search-limit 5 --include-id scored_0006 --include-id scored_0768 --include-id scored_0439 --include-id scored_0082 --include-id scored_0362 --include-id scored_0307 --include-id scored_0596 --include-id scored_0429 --include-id scored_0886 --include-id scored_0575 --include-id scored_0191 --include-id scored_0127 --include-id scored_0942 --include-id scored_0862 --include-id scored_0736 --include-id scored_0213 --include-id scored_0811 --include-id scored_0143 --include-id scored_0561 --include-id scored_0955 --include-id scored_0187 --include-id scored_0618 --include-id scored_0949 --include-id scored_0500 --include-id scored_0495 --include-id scored_0035 --include-id scored_0430 --include-id scored_0652 --include-id scored_0816 --include-id scored_0390 --include-id scored_0503 --include-id scored_0256
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-costweighted-complementarity-seed20261309.csv
```

The current locally validated authorial candidate is **229,062**. Cost-weighted
selection helped as a complementary source, although its direct standalone
pilot did not improve on the prior best.

## Bounded exact register-state search

`ValueDagCompactor` selects among producers already present in candidate
program DAGs. Its optional MILP does not enumerate arbitrary instruction
sequences, so it does not prove a globally shortest register program. To
measure that gap, `santa_elf.exact_search` implements breadth-first search
over complete register contents and a target-coverage bit mask. Each
transition enumerates legal `+`, positive `-`, `*`, and exact `/`, and may
write to an occupied register or the first empty register. BFS guarantees
minimum instruction count for any returned program; explicit state and depth
cutoffs report nonoptimal statuses without claiming a proof.

The frozen scored sample selected all 11 puzzles with at most three targets
and incumbent programs no longer than 40 instructions. With limits of eight
steps and 20,000 states per puzzle, exact search proved an optimum for all 11,
visiting between 5 and 17,266 states. Every exact optimum matched the
incumbent length, so the full fallback-preserving CSV remained **229,062**
instructions and passed replay validation across all 1,000 puzzles. This
pilot found no score improvement. Eight unit tests cover register overwrite,
coverage after target registers are overwritten, simulator legality,
both operand orders for subtraction and exact division, and state/depth
cutoffs, including the strict `max_states` contract for newly discovered goal
states.

Reproduce the experiment with:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_exact_search.py" -v
python scripts/run_exact_shortest_pilot.py --baseline artifacts/authorial-graph-union-costweighted-complementarity-seed20261309.csv --output artifacts/authorial-exact-shortest-pilot-seed20261310.csv --limit 11 --max-targets 3 --max-incumbent 40 --max-steps 8 --max-states 20000
python -m santa_elf validate data/puzzles.csv artifacts/authorial-exact-shortest-pilot-seed20261310.csv
```

## Fresh forward target-guided beam pilot

To probe a search direction distinct from the existing target-order
construction and reverse native beam, a small forward beam appended legal
arithmetic operations to the puzzle's starting registers. It ranked generated
values first by whether they enabled a target in one more operation, then by
logarithmic distance to the target. The probe retained at most 12 states,
searched at most 8 levels, and considered at most 32 locally ranked extensions
per state. It did not use public programs or rows.

On `scored_0989` (12 targets), a related shallow run used width 12, depth 10,
and 24 extensions per state, with a 2,616-extension cap. It finished in
0.102 seconds and found no target. This result indicates that shallow
start-only growth does not reach the scale of this puzzle's targets; it is not
a negative result about deeper search.

The target-directed run used `scored_0485`, whose sole target is 2 and whose
starting values are 7 and 8. It generated `8 - 7 = 1`, then `1 + 1 = 2`, in
two steps and six expansions. Independent replay with the repository
simulator covered target 2. The incumbent program also uses two instructions,
so the measured result is a tie and provides no score improvement. The
fallback-preserving 1,000-row baseline independently replay-validated at
**229,062** instructions. Thus this experiment's candidate total remains
**229,062**, 104,220 above the 124,842 reference, and the objective remains
open. The pilot code was exploratory and not retained as a reusable runner;
no full-candidate synthesis or broader score claim is made.

The existing `BinaryConstructionSolver` was also tried with a minimal
configuration on a 12-target puzzle, but it consumed about 257 seconds of CPU
without producing a first result and was stopped. Earlier reduced
configurations showed the same lack of timely checkpoint progress. This is a
runtime diagnostic, not a scored candidate result.

### Complementarity-ranked graph recombination

A separate ranking signal measured intermediate-value complementarity among
three local authorial programs per puzzle: the incumbent, the expanded local
graph union, and the prior MILP rewrite output. For each program, terminal
register values were replayed; starting values and required targets were
removed. Puzzles outside the top 384 by cost were ranked by incumbent length
times the count of helper values not common to all three programs. The top
32 were selected. To respect shared host memory, synthesis ran with two
workers, two source-order restarts, 2-second MILP calls, and bounded internal
rewrite catalogs (128 anchors, eight producers).

An eight-puzzle pilot improved one case (`scored_0935`, 271 to 268), saving
three instructions. The complete candidate replay-validated at **229,064**
across all 1,000 puzzles, 104,222 above the 124,842 reference. This is an
authorial local result; no public solution rows were used. The explicit
sources override the default source catalog, which makes this run
reproducible in a clean checkout with only the named artifacts.

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-structural-pilot-seed20261306.csv --output artifacts/authorial-graph-union-complementarity-pilot-seed20261308.csv --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv --hard-count 1 --hard-offset 0 --random-count 0 --seed 20261308 --producer-order-restarts 2 --rewrite-rounds 2 --workers 2 --strategy milp --milp-time-limit 2 --two-step --internal-rewrites --internal-anchor-limit 128 --internal-producer-limit 8 --two-step-anchor-limit 128 --producer-search-limit 4 --include-id scored_0935 --include-id scored_0936 --include-id scored_0413 --include-id scored_0206 --include-id scored_0351 --include-id scored_0407 --include-id scored_0384
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-complementarity-pilot-seed20261308.csv
python -m unittest discover -s tests -p "test_native_pilot.py" -q
```

The graph pilot now uses explicit `--alternate` paths as its exact source
catalog; when none are specified, it retains the historical default catalog.
Unit tests cover both source-selection behavior and explicit sample ID
selection. The current candidate is **229,064** instructions.

### Evaluated experiment: positional-radix native fallback

Native trace output on the five longest authorial programs showed repeated
fallbacks when reverse search could not complete a target recipe. To test an
independent construction route, the native solver gained an opt-in positional
fallback for bases 16, 32, 64, 128, and 256. It shares radix prefixes and digit
recipes in the locally built value DAG and retains the shortest compiled
candidate. The `--lift-anchors` option also bounds the factor/remainder pair
search independently of simple reverse transitions; zero preserves the
original all-anchor behavior.

The route passed an exact replay fixture and shortened its synthetic large
target relative to binary construction. It did not improve the scored
candidate: a five-hard-puzzle pilot and a stratified 20-puzzle sample both
retained the 235,484 baseline with zero wins. Combining its raw graph with the
baseline and trying internal producer rewrites also left the hardest case at
542 instructions. A 512-anchor, five-million-expansion single-target search
hit its expansion cap without finding a path, so that setting was not retained.
The feature remains opt-in for future parents; it is not included in the
235,484 result.

Reproduce the stratified sample with:

```powershell
python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-winner-ablation-seed20261224.csv --output artifacts/authorial-native-radix-fallback-sample20-seed20261232.csv --seed 20261232 --hard-count 1 --hard-offset 0 --random-count 19 --width 32 --depth 6 --seeds 32 --anchors 48 --lift-anchors 12 --expansions 50000 --candidate-slack 2 --candidate-limit 8 --target-orders ascending --puzzle-beams 1 --radix-fallbacks --puzzle-timeout 15
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-radix-fallback-sample20-seed20261232.csv
```

## Evaluated experiment: shared target differences

The new route miner takes a pair of required targets as pivots and proposes
their positive difference as a shared modulus. Other targets may then be
written as `quotient * modulus + centered_residual`. The graph includes the
subtraction producer for the pivot pair and quotient/residual helper programs
generated from puzzle starts. MILP graph selection chooses among these routes
and the incumbent producers; exact replay gates every candidate.

On a synthetic seven-target fixture, the method reduced the program from 41 to
35 instructions. The first scored pilot ranked puzzles by estimated quotient
compression, tested 40, improved four, and saved seven instructions. The
full pass covered all 265 puzzles with at least one route under the fixed
discovery limits. It improved three additional puzzles and saved three more
instructions, yielding **235,500** total from the 235,510 baseline. Across
both runs, seven puzzles improved and ten instructions were saved. Independent
CLI validation confirmed all 1,000 programs. The remaining gap to 124,842 is
**110,658**; the objective remains open.

Reproduce the full pass from the previous validated MILP candidate with:

```powershell
python scripts/run_shared_difference_pilot.py --baseline artifacts/authorial-graph-union-milp-full-seed20261328.csv --output artifacts/authorial-shared-difference-pilot-seed20261330.csv --limit 40 --workers 8 --milp-time-limit 2 --residual-limit 16 --minimum-modulus 64 --minimum-consumers 3 --modulus-limit 16
python scripts/run_shared_difference_pilot.py --baseline artifacts/authorial-shared-difference-pilot-seed20261330.csv --output artifacts/authorial-shared-difference-full-seed20261331.csv --limit 1000 --workers 8 --milp-time-limit 1 --residual-limit 16 --minimum-modulus 64 --minimum-consumers 3 --modulus-limit 16
python -m santa_elf validate data/puzzles.csv artifacts/authorial-shared-difference-full-seed20261331.csv
```

A residual-32/top-four follow-up evaluated 40 cases in 604.12 seconds and found no improvements; its full fallback-preserving output validated at 235,500. Reproduce it with `python scripts/run_shared_difference_pilot.py --baseline artifacts/authorial-shared-difference-pilot-seed20261330.csv --output artifacts/authorial-shared-difference-residual32-top4-pilot-seed20261334.csv --limit 40 --workers 8 --milp-time-limit 2 --residual-limit 32 --minimum-modulus 64 --minimum-consumers 3 --modulus-limit 4`.\n\nIncreasing the residual limit to 256 generated 133 routes for the first
high-ranked puzzle and did not improve it. That wider candidate graph was too
costly for this configuration, so it was stopped before a broader score claim.

## Evaluated experiment: full MILP graph-union sweep

The preceding 235,657-instruction local candidate was refined by running the
graph-union MILP selector on all 1,000 puzzles. Each puzzle used a one-second
MILP time limit, eight locally generated authorial alternate CSVs, bounded
two-step and internal rewrites, and the prior authorial program as fallback.
The sweep saved 147 instructions and produced **235,510** total in 2,887.48
seconds. Independent CLI validation replayed all 1,000 programs and confirmed
the same total. The gap to 124,842 is **110,668**; the objective remains open.

A follow-up raised the per-puzzle MILP limit to ten seconds on 12 highest-cost
and 12 seeded-random puzzles. It found no strict improvements in 160.70 seconds,
so a higher solver time limit alone is not supported as the next full-sweep
direction. See the public [solver methods report](https://github.com/Hansen0223/Santa_2026/blob/main/collaboration/methods.md)
for broader high-level work on shared multi-target search; this project uses
that research only to guide independently written experiments.

Reproduce the run with the locally generated files under ignored `artifacts/`:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-union-milp-current-seed20261327.csv --output artifacts/authorial-graph-union-milp-full-seed20261328.csv --seed 20261328 --hard-count 1 --random-count 999 --workers 8 --strategy milp --milp-time-limit 1 --two-step --internal-rewrites --internal-anchor-limit 128 --internal-producer-limit 8 --two-step-anchor-limit 128 --producer-search-limit 4 `
  --alternate artifacts/authorial-synthesis-candidate-graph-expanded-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-multi-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-refined-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-union-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-diverse-full.csv `
  --alternate artifacts/authorial-synthesis-milp-expanded-sources-full.csv `
  --alternate artifacts/authorial-synthesis-milp-extra-sources-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-longer-full.csv
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-milp-full-seed20261328.csv
```

## Evaluated experiment: expanded authorial graph recombination

### Initial authorial graph union

#### Initial authorial graph union

The initial full graph-union pass combined 33 locally generated value DAGs and reduced the validated candidate from 241,782 to **237,436** instructions, saving 4,346. The recombiner builds a new value DAG per puzzle, applies bounded target/helper rewrites, and compiles a fresh legal program. It does not copy rows from public solutions. Independent CLI validation passed all 1,000 programs.

### Expanded authorial source catalog

A follow-up added 15 distinct locally generated artifacts from recent native-beam and MILP synthesis experiments. Greedy graph selection with two-step and internal rewrites saved a further 245 instructions, producing **237,191** total. The remaining gap to 124,842 is **112,349**, so the objective remains open.

### Follow-up graph recombination

After the native search reached 235,659, a second graph-recombination pass tested additional, structurally different local checkpoints on a cost-ranked and seeded sample. The optimizer used the 235,659 candidate plus eight locally generated alternates, bounded target/helper rewrites, and exact replay. It improved one of 24 programs (`scored_0371`, 163 to 162), producing a validated full candidate of **235,658**. The gap to 124,842 is 110,816 instructions; the objective remains open. Reproduce the pass with:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-native-beam-parent-diverse-width256-seed20261316.csv --output artifacts/authorial-graph-union-round3-pilot-seed20261320.csv --hard-count 12 --random-count 12 --workers 4 --strategy greedy --two-step --internal-rewrites --internal-anchor-limit 128 --internal-producer-limit 8 --two-step-anchor-limit 128 --producer-search-limit 4 `
  --alternate artifacts/authorial-synthesis-candidate-graph-expanded-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-multi-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-refined-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-union-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-diverse-full.csv `
  --alternate artifacts/authorial-synthesis-milp-expanded-sources-full.csv `
  --alternate artifacts/authorial-synthesis-milp-extra-sources-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-longer-full.csv
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-round3-pilot-seed20261320.csv
```

Two follow-up probes found no additional gains. The native beam was tested on
the eight highest-cost puzzles matching the independent-target input profile
with four target orders and two beam widths; all candidates were longer than
their incumbent and the full CSV stayed at 235,658. A second native pass
tested the 32 highest-cost puzzles with at least ten targets at a bounded
budget and also found no gains. Finally, graph recombination tested eight
diverse local authorial sources on 12 cost-ranked and seeded puzzles and found
no gain. These negative results suggest the remaining opportunity is a new
recipe-generation method rather than more target-order, beam-width, or
checkpoint-union sweeps. The native pilot now supports input-only
`independent-targets` and `many-targets` profiles so later experiments can
target these cohorts reproducibly.

### Grouped intermediate rebuild and producer-order restarts

Public [experiment notes](https://github.com/Hansen0223/Santa_2026/blob/main/collaboration/methods.md)
describe searching around small groups of existing intermediate values. This
repository tested a distinct local implementation:
select incumbent intermediates by source-use count, rebuild them together with
all puzzle targets from the official starts, then recombine those rebuilt
programs with the incumbent value graph. On `scored_0401` (six targets, 41
instructions), one group of one anchor and four disjoint groups of three
anchors produced programs of 42–46 instructions. Recombining those candidates
with the incumbent produced no improvement. A more ambitious run on the
highest-cost 31-target puzzle was stopped after exceeding two minutes without
finishing its first group. The experimental driver is
`scripts/run_group_rebuild_pilot.py`; it uses no external programs or source
code.

The graph optimizer also received deterministic producer-order restarts. Three
source orderings were tried for each of four hardest and four seeded-random
puzzles with eight diverse local source graphs, two-step rewrites, and internal
producer rewrites. It found no shorter program in 205.58 seconds. This
suggests producer order and small retained-anchor groups do not explain the
remaining gap on these cases. Before the MILP full sweep, the measured
objective was 235,658.

The full pass took 4,446.86 seconds. Reproduce it from the earlier 237,436 candidate with the following command; all `--alternate` files are ignored, local authorial synthesis outputs:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py --baseline artifacts/authorial-graph-recombination-shuffled-full-seed20261284.csv --output artifacts/authorial-graph-union-expanded-full-20261287.csv --hard-count 1 --hard-offset 0 --random-count 999 --workers 8 --strategy greedy --two-step --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16 --producer-search-limit 4 `
  --alternate artifacts/authorial-synthesis-candidate-graph-expanded-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-multi-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-refined-pilot.csv `
  --alternate artifacts/authorial-synthesis-candidate-graph-union-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-diverse-full.csv `
  --alternate artifacts/authorial-synthesis-milp-diverse-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-expanded-sources-full.csv `
  --alternate artifacts/authorial-synthesis-milp-expanded-sources-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-extra-sources-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-full.csv `
  --alternate artifacts/authorial-synthesis-milp-longer-full.csv `
  --alternate artifacts/authorial-synthesis-milp-longer-pilot.csv `
  --alternate artifacts/authorial-synthesis-milp-native-expanded-pilot.csv `
  --alternate artifacts/authorial-synthesis-native-beam-expanded-pilot.csv `
  --alternate artifacts/authorial-synthesis-native-beam-order-sweep.csv
python -m santa_elf validate data/puzzles.csv artifacts/authorial-graph-union-expanded-full-20261287.csv
```

## Evaluated experiment: parent-diverse native beam continuation

The native puzzle beam can generate many near-best target recipes from one
partial DAG. Its new opt-in parent-diverse policy retains the best child from
each input state before filling the remaining beam slots by global rank. A
native unit test covers this selection rule. Existing behavior remains the
default.

A matched high-budget run on eight scored puzzles selected the same two wins
and same 237,168 full-candidate total as the default policy, while taking
256.39 seconds compared with 380.24 seconds; the default remains unchanged
because this was one matched runtime sample. The opt-in policy was then used
in 23 fresh native batches (the first of 24 total batches used the default).
With hard-rank offsets and seeded random cases, the first 23 batches evaluated
184 puzzle cases, shortened 53 programs, and saved 1,408 instructions. Batch
20261316 added three wins among seven completed searches; one additional hard
case hit its 300-second per-puzzle timeout and safely retained the baseline.
The 24-batch chain evaluated 192 cases, shortened 56 programs, and saved 1,532
instructions from the fully validated 237,191 candidate. The resulting
1,000-program CSV validates at **235,659**, still 110,817 above 124,842. The
latest batch took 843.15 seconds of native search. The rank offset prevents
each batch from spending its hard slot on the same longest puzzle. Full
configuration and a reproducible chaining command are in the [native search
design](native-beam-search-design.md).

## Evaluated experiment: shared scaled differences

The research phase identified a useful multi-output pattern: one target can
sometimes be expressed from three other puzzle values as
`anchor +/- scale * (left - right) + residual`. Public method notes describe
searching for such scaled differences across four targets; that observation
motivated this first-party route miner. This implementation was written for
this repository, uses only starting values, targets, and its local authorial
incumbent, and does not import public code or program rows. See the high-level
[published method notes](https://github.com/Hansen0223/Santa_2026/blob/main/generative/NOTICE.md).

`discover_scaled_difference_routes` ranks a bounded number of exact routes per
target by local operation and helper costs. `synthesize_scaled_difference_candidate`
adds their producer alternatives to the existing value DAG, synthesizes missing
small constants from puzzle starts, and lets the cycle-aware graph selector
compile legal 48-register programs. The runner validates candidates during
search, keeps only strict per-puzzle gains, and replays the full final CSV.

A first eight-puzzle sample saved three instructions across two puzzles. The
full pass then used residual limit 16, scale limit 1,024, and two retained
routes per target over all 1,000 scored puzzles. It considered 10,248 routes,
improved 106 programs, and saved 226 instructions in 2,880.48 seconds. Starting
from the fully validated 242,438 candidate, the output passed independent
validation at **242,212** instructions, 117,370 above the 124,842 target. The
pass is reproducible with:

```powershell
python scripts/run_scaled_difference_pilot.py --baseline artifacts/authorial-scaled-difference-seed20261273.csv --output artifacts/authorial-scaled-difference-full-seed20261274.csv --hard-count 1000 --random-count 0 --seed 20261274 --residual-limit 16 --scale-limit 1024 --routes-per-target 2
python -m santa_elf validate data/puzzles.csv artifacts/authorial-scaled-difference-full-seed20261274.csv
```

The full 100-test suite passes. This is a verified gain, but the remaining gap
shows that isolated multi-target rewrites and repeated native pilots are not
enough to meet the authorial objective; a stronger shared-graph search is
needed.

A higher-budget follow-up tested residual limit 32, scale limit 2,048, and eight
routes per target on one highest-cost plus 23 seeded-random puzzles. It examined
953 retained routes and shortened two programs by one instruction each in
117.01 seconds, taking the full validated candidate from 242,212 to **242,210**.
Since the added budget produced only two more instructions on this sample, it
was not expanded to all 1,000 puzzles. Reproduce it with:

```powershell
python scripts/run_scaled_difference_pilot.py --baseline artifacts/authorial-scaled-difference-full-seed20261274.csv --output artifacts/authorial-scaled-difference-wide-seed20261275.csv --hard-count 1 --random-count 23 --seed 20261275 --residual-limit 32 --scale-limit 2048 --routes-per-target 8
python -m santa_elf validate data/puzzles.csv artifacts/authorial-scaled-difference-wide-seed20261275.csv
```

## Evaluated experiment: checkpointed native search

The previous runner captured an entire 24-puzzle native batch before writing
its output, so one pathological puzzle could hide all progress. A new runner
isolates each puzzle in its own native process, applies a per-puzzle timeout,
replays every completed candidate, and writes a full baseline-preserving CSV
checkpoint after each case. This changes experiment recoverability without
changing the synthesis method or using public program rows.

Using width 32, depth 6, 192 seeds, 384 anchors, 250,000 expansions, and a
120-second per-puzzle limit, a fixed sample of the highest-cost puzzle plus 23
seeded random puzzles completed in 608.10 seconds with no timeouts. Two
programs improved (`scored_0519`: 128 to 113; `scored_0753`: 135 to 122),
saving 28 instructions. The full 1,000-program artifact independently
validated at **242,182**, 117,340 above the 124,842 reference. The target
remains unmet. Reproduce the pass with:

```powershell
python scripts/run_checkpointed_native_pilot.py --baseline artifacts/authorial-scaled-difference-wide-seed20261275.csv --output artifacts/authorial-native-beam-checkpointed-seed20261277.csv --seed 20261277 --hard-count 1 --random-count 23 --width 32 --depth 6 --seeds 192 --anchors 384 --expansions 250000 --candidate-slack 3 --candidate-limit 16 --puzzle-beam 4 --timeout 120
python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-checkpointed-seed20261277.csv
```

The runner's checkpoints preserve the incumbent for puzzles that time out or
do not improve. A timeout is recorded per puzzle and does not discard prior
completed work.

## Evaluated experiment: shared approximate-product routes

A public progress report noted recurring target structure around shared square and product values. That observation motivated a new input-only search operator; no public implementation or candidate rows were used. See [Hansen0223's progress notes](https://github.com/Hansen0223/Santa_2026/blob/main/PROGRESS.md). The local miner proposes approximate square-root hubs, quotient-derived partners, and target identities of the form `k * a * b + r`, with a bounded signed residual `r`. It builds any missing hub, multiplier, and residual using the repository's binary constructor, adds the new products to a locally generated value DAG, and chooses producers with the existing MILP optimizer plus deterministic greedy fallback. Every selected program is replayed and accepted only when strictly shorter than its incumbent.

Starting from the 261,383 authorial candidate, a deterministic randomized target-order pilot saved two instructions, giving 261,381. A residual cap of 256 improved 149 of 594 route-eligible puzzles and saved 777 instructions, reaching 260,380. Raising the cap to 512 improved 77 of 636 puzzles by a further 578 instructions, reaching 259,802. A cap of 1,024 found 671 eligible puzzles; its top-100 pilot saved 213 instructions, and the full eligible sweep improved 72 puzzles by another 513, reaching **259,076** over all 1,000 scored puzzles. The latest CSV passed the repository's full submission validation. This is still 134,234 above the 124,842 reference, so the objective remains open.

Subsequent continuation from the authorial internal-rewrite candidate (256,633) raised the residual cap to 1,048,576 and multiplier cap to 1,024. The top-100 pilot reduced the score to 253,531; continuing through all 928 eligible puzzles produced **252,024**, improving 138 puzzles and saving 1,507 instructions in 1,968.54 seconds. Widening the hub catalog from 24 to 40 and retaining up to 32 routes per target was then tested on the top 100 cases. That pilot saved 56 instructions in 475.49 seconds, so it was expanded to all 928 eligible puzzles. The full continuation from that checkpoint saved a further 497 instructions, with 94 strict improvements, in 2,968.86 seconds. The combined wider-route change saved 553 instructions from 252,024 and produced a fully replay-validated **251,471** candidate across all 1,000 puzzles. Reproduce the final sweep with `python scripts/run_shared_product_pilot.py --baseline artifacts/authorial-shared-product-routes32-hubs40-top100.csv --output artifacts/authorial-shared-product-routes32-hubs40-all.csv --limit 1000 --workers 8 --milp-time-limit 2 --residual-limit 1048576 --multiplier-limit 1024 --hub-limit 40 --routes-per-target 32`, then validate with `python -m santa_elf validate data/puzzles.csv artifacts/authorial-shared-product-routes32-hubs40-all.csv`. The remaining gap to 124,842 is 126,629; the objective is open.

### Native beam continuation on fresh random samples

With the wider-route candidate frozen at 251,471, ten native search batches were chained using only puzzle inputs and the current authorial candidate. The first batch used 12 highest-cost puzzles and 12 seeded random puzzles; the next nine used one highest-cost puzzle and 23 seeded random puzzles each. All runs used width 64, depth 8, 256 seeds, 512 anchors, one million expansions, candidate slack 3, candidate limit 16, ascending target order, and puzzle beam 4. The runner independently replayed every candidate, selected only strict per-puzzle improvements, and wrote a full 1,000-row fallback-preserving CSV after each batch.

| Seed | Baseline | Candidate | Saved | Strict wins | Search seconds |
|---:|---:|---:|---:|---:|---:|
| 20261213 | 251,471 | 251,405 | 66 | 5 | 721.01 |
| 20261214 | 251,405 | 251,247 | 158 | 5 | 809.96 |
| 20261215 | 251,247 | 250,902 | 345 | 13 | 738.67 |
| 20261216 | 250,902 | 250,606 | 296 | 9 | 818.18 |
| 20261217 | 250,606 | 250,172 | 434 | 10 | 661.54 |
| 20261218 | 250,172 | 249,855 | 317 | 10 | 665.43 |
| 20261219 | 249,855 | 249,629 | 226 | 7 | 678.03 |
| 20261220 | 249,629 | 249,401 | 228 | 11 | 604.04 |
| 20261221 | 249,401 | 248,989 | 412 | 10 | 755.41 |
| 20261222 | 248,989 | 248,876 | 113 | 8 | 632.56 |
| 20261223 | 248,876 | 248,632 | 244 | 10 | 644.48 |
| 20261224 | 248,632 | 248,300 | 332 | 9 | 585.39 |
| 20261225 | 248,300 | 247,940 | 360 | 9 | 793.46 |
| 20261226 | 247,940 | 247,726 | 214 | 6 | 689.62 |
| 20261227 | 247,726 | 247,487 | 239 | 7 | 744.54 |
| 20261228 | 247,487 | 247,181 | 306 | 7 | 755.92 |
| 20261229 | 247,181 | 247,039 | 142 | 5 | 707.94 |
| 20261230 | 247,039 | **246,733** | 306 | 10 | 639.83 |

Together the eighteen batches saved 4,738 instructions over the 251,471 candidate in 12,646.01 search seconds. The final output passed `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-deep-seed20261230.csv`, validating all 1,000 programs. This remains 121,891 above the 124,842 reference, so the authorial objective remains open. Reproduce the last step from the preceding checkpoint with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-deep-seed20261229.csv --output artifacts/authorial-native-beam-deep-seed20261230.csv --hard-count 1 --random-count 23 --seed 20261230 --width 64 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 4`.

### Follow-up target-order search

Follow-up samples tested target-order choices, puzzle-beam widths, and local residual-beam width. An eight-puzzle order sweep lowered 246,733 to 246,634 (99 saved). On one hardest plus seven seeded-random puzzles, ascending, balanced-radix, and seeded-random traversals saved 71 instructions in total: only `scored_0747` improved (271 to 200), validating at 246,563. A sixteen-puzzle ascending batch saved 234 instructions in 485.51 seconds, validating at 246,329. Repeating the deep ascending search on the eight currently most expensive puzzles found no gains in 259.85 seconds. Four subsequent beam-4 batches each sampled one hardest plus 23 seeded-random puzzles: seeds 20261236, 20261237, 20261238, and 20261239 improved 7, 6, 3, and 8 programs, saving 200, 266, 81, and 114 instructions, respectively. A matched eight-puzzle ablation found one 94-instruction gain with puzzle beam 8 (`scored_0878`, 295 to 201), while beam 4 found no wins on that sample. Three further 24-puzzle beam-8 runs saved 297, 158, and 197 instructions with 6, 5, and 7 strict wins, taking 1,668.00, 1,399.88, and 1,693.72 seconds. Three subsequent beam-4 batches saved 277, 90, and 275 instructions across 6, 4, and 7 wins, taking 749.15, 725.27, and 793.55 seconds. On another fixed eight-puzzle sample, ascending order with beam 8 found a nine-instruction improvement (`scored_0347`, 201 to 192) in 607.75 seconds. The balanced-radix order on that same sample exceeded 25 minutes of CPU without completing and was stopped; it produced no output. Increasing the local residual beam to 128 while keeping puzzle beam 8 saved 100 instructions on an eight-puzzle sample in 469.70 seconds. Three 24-puzzle continuations saved 268, 155, and 144 instructions across 8, 8, and 5 wins, taking 1,080.63, 1,221.94, and 1,473.93 seconds. A fourth 24-puzzle run exceeded 30 minutes of CPU without completing and produced no artifact. A width-256 continuation from the 243,597 candidate tested one hardest and seven seeded-random puzzles, saving 59 instructions in a single strict win on `scored_0649` (199 to 140) in 737.20 seconds. Six subsequent eight-puzzle samples were tested sequentially: width 256 with seeds 20261257, 20261258, 20261259, and 20261260 saved 17, 126, zero, and 142 instructions; width 512 with seeds 20261261 and 20261262 saved 25 and 49. Across the five improving batches, eleven programs were shortened; the no-gain batch retained its baseline. Full retained-baseline CSVs were independently validated after every gain, lowering the score successively to 243,521, 243,395, 243,253, 243,228, and **243,179**, 118,337 above the reference. The latest width-512 run took 366.23 seconds; its reproduction command is recorded below. The preceding dynamic-target pilot saved seven instructions across a 16-puzzle sample, reaching 243,597. Ascending and randomized width-128 tests on the eight most expensive puzzles found no improvements. A separate dynamic target scheduling sample of eight hard plus eight seeded-random puzzles improved `scored_0069` from 541 to 534. All completed candidates were validated across all 1,000 puzzles. Fresh randomized samples and wider beams remain more productive than repeatedly searching only the most expensive cases.

Reproduce the seed-20261262 checkpoint with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width512-seed20261261.csv --output artifacts/authorial-native-beam-width512-seed20261262.csv --hard-count 1 --random-count 7 --seed 20261262 --width 512 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8`, followed by `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-width512-seed20261262.csv`. At that checkpoint the authorial objective remained open by 118,337 instructions.

The latest continuation used `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width512-seed20261262.csv --output artifacts/authorial-native-beam-width512-seed20261263.csv --hard-count 1 --random-count 7 --seed 20261263 --width 512 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8`. It saved 135 instructions across two of eight sampled puzzles in 578.65 seconds. Independent validation confirmed 1,000 programs and **243,044** total instructions, leaving a gap of 118,202 to the reference.

Two more width-512 samples (seeds 20261264 and 20261265) saved 44 instructions in one win over eight puzzles and 279 across seven wins over 24 puzzles, taking 588.77 and 1,977.58 seconds. A matched 24-puzzle width-128 sample (seed 20261266) saved 43 across three wins in 1,795.16 seconds. All three retained-baseline CSVs passed independent full validation; the candidate reached **242,678** instructions, 117,836 above the reference. Reproduce the latest run with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width256-seed20261265.csv --output artifacts/authorial-native-beam-width128-seed20261266.csv --hard-count 1 --random-count 23 --seed 20261266 --width 128 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8`, followed by `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-width128-seed20261266.csv`.

Three further 24-puzzle width-256 samples (seeds 20261267, 20261268, and 20261269) saved 37, 48, and 147 instructions across three, two, and five wins, taking 2,014.42, 2,805.67, and 2,102.19 seconds. Each full retained-baseline output passed independent validation. Together they reduced the candidate from 242,678 to **242,446**, 117,604 above the reference. Reproduce the latest improvement with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width256-seed20261268.csv --output artifacts/authorial-native-beam-width256-seed20261269.csv --hard-count 1 --random-count 23 --seed 20261269 --width 256 --depth 8 --seeds 256 --anchors 512 --expansions 1000000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 8`, followed by `python -m santa_elf validate data/puzzles.csv artifacts/authorial-native-beam-width256-seed20261269.csv`.

### Bounded native follow-up

A width-256, 24-puzzle run with the same one-million-expansion cap as the preceding batches continued consuming CPU far beyond its observed runtime range without producing output. It was stopped before writing a candidate; the validated 242,446 baseline remained intact. The follow-up used a lower width and expansion cap on one highest-cost puzzle and seven seeded-random puzzles: `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-native-beam-width256-seed20261269.csv --output artifacts/authorial-native-beam-bounded-seed20261272.csv --hard-count 1 --random-count 7 --seed 20261272 --width 32 --depth 6 --seeds 192 --anchors 384 --expansions 250000 --candidate-slack 3 --candidate-limit 16 --target-orders ascending --puzzle-beams 4`. It saved five instructions on `scored_0922` (29 to 24) in 220.55 seconds. The complete output independently validated at **242,441** across 1,000 programs, leaving a 117,599-instruction gap to the 124,842 authorial target. The gain is real but small; the bounded setting is suitable for sampling, not evidence that repeated pilots alone can close the remaining gap.

Reproduce the latest pass from the 259,802 authorial CSV with `python scripts/run_shared_product_pilot.py --baseline artifacts/authorial-shared-product-residual512-all-pilot.csv --output artifacts/authorial-shared-product-residual1024-all-pilot.csv --limit 671 --workers 6 --milp-time-limit 2 --residual-limit 1024`. The runner ranks route-eligible puzzles deterministically by route count, then baseline length and ID. Intermediate artifacts are ignored by Git. Earlier experiments in this document record the 261,383 checkpoint and its reproduction.

## Evaluated experiment: shared internal producer rewrites

The value-DAG optimizer now has an opt-in search over exact one-operation alternatives for shared non-target values already present in a locally generated incumbent. Candidate anchors are selected from high-fanout DAG values; bounded `+`, `-`, `*`, and exact `/` producer proposals are added while keeping the incumbent producer. Existing dependency-cycle checks, register allocation, and simulator replay determine whether a proposal can participate in a shorter graph. The recorded greedy sweep generated up to 16 alternatives per value but, due to a search-loop cap, evaluated only the first four alternatives for each retained value. A follow-up expanded the loop to a configurable number; testing all 16 alternatives on the four costliest puzzles did not improve them. Each recorded batch examined the next 24 highest-cost ranked entries and wrote a full 1,000-row candidate, retaining the prior program unless a strict improvement was found.

Starting from the fully validated 259,076 candidate, internal rewrite and producer selection batches reduced the total to **256,633**, saving 2,443 instructions. The final 24-entry batch (rank offset 384) saved 251 instructions in 646.35 seconds. Cumulative scope is described as a ranked top-cost sweep: because ranking is recomputed after each candidate and ties may reorder, the offsets do not prove that 408 distinct puzzles were examined. The final CSV passed `python -m santa_elf validate data/puzzles.csv artifacts/authorial-internal-rewrites-wide-top408.csv`, which validated all 1,000 programs. The remaining gap to 124,842 is 131,791 instructions; this experiment improves the candidate but does not meet the objective.

Run one reproducible batch from a validated authorial baseline with `python scripts/run_authorial_candidate_graph_pilot.py --baseline <validated-authorial-csv> --output <output-csv> --hard-count 24 --hard-offset <rank-offset> --random-count 0 --workers 8 --strategy greedy --baseline-only --internal-rewrites --internal-anchor-limit 256 --internal-producer-limit 16 --producer-search-limit 4`. Chain the next batch from the preceding output and advance the rank offset by the requested batch size. Local artifacts are ignored by Git.


### Bounded two-step target recipes

The graph optimizer can also construct a missing helper from two observed values, then use that helper in one final target operation. The first scored attempt used all observed values as anchors on 12 costliest puzzles; it was stopped after several minutes without completing a case. A bounded version ranks values by producer fanout and DAG depth, always retaining starting and target values, and limits helper generation to a configurable anchor count. A one-puzzle pilot with 32 anchors and four producer alternatives still took 140.42 seconds and did not improve the 542-instruction incumbent for `scored_0744`. It therefore has no score gain to report and is not used as a default solver pass. The controls are exposed as `--two-step-anchor-limit` and `--producer-search-limit`; their default values preserve a small bounded search. Synthetic validity and bound checks pass in the unit suite.

The most recent full graph-union run used 33 locally generated authorial programs as alternate value-DAG sources, combined with the existing 241,782-instruction incumbent. It tested all 1,000 scored puzzles in seeded shuffled order with the greedy graph selector, two-step target recipes, and bounded internal rewrites (256 anchors, 16 producers, producer search limit 4). It improved 450 puzzles and saved 4,346 instructions, producing a fully validated candidate of **237,436**. The final local command was:

```bash
python scripts/run_authorial_candidate_graph_pilot.py \
  --baseline artifacts/authorial-graph-recombination-pilot-seed20261282.csv \
  --output artifacts/authorial-graph-recombination-shuffled-full-seed20261284.csv \
  --hard-count 1 --hard-offset 0 --random-count 999 --workers 8 \
  --strategy greedy --two-step --internal-rewrites \
  --internal-anchor-limit 256 --internal-producer-limit 16 \
  --producer-search-limit 4
python -m santa_elf validate data/puzzles.csv \
  artifacts/authorial-graph-recombination-shuffled-full-seed20261284.csv
```

The output is checkpointed after every completed puzzle and retains the incumbent unless a strict shorter candidate passes replay. No public programs or rows are read. The authorial target remains open: 237,436 is 112,594 instructions above the 124,842 reference.

## Evaluated experiment: two-product sum routes

A separate target-only miner searched for identities combining two products and a signed residual, then synthesized any required helpers from puzzle inputs and used the incumbent as a fallback graph. Although this is a broader arithmetic representation than a single product route, the costliest-puzzle pilot found eligible routes on only two of the 20 selected cases and produced no shorter program. It was not scaled to a full pass. This is a negative pilot result, not evidence that the whole route family cannot help.

## Hypotheses to test

1. Target scheduling affects which intermediates survive and how many later targets become one-step constructions; numeric ascending order is not universally best.
2. A bounded shared-value search can discover useful intermediate arithmetic values that are not listed targets, then amortize their cost over multiple targets.
3. Backward residual/factor proposals from unsolved targets can narrow the forward search: for known value `a` and target `t`, consider positive bounded values such as `t-a`, `t+a`, `t/a`, `a/t`, and exact factor quotients where the operation is legal.
4. A multi-start beam or iterated local search can explore target order and value-set choices while retaining the best fully replayable candidate.

## Evaluated experiment: seed reusable expression factors

The shared-expression-factor experiment inspected the bounded expression DAG generated from puzzle starting values and seeded non-target values dividing multiple targets. On 200 practice puzzles it produced 55,795 instructions, but this is not a clean ablation against the older 75,841 baseline because the solver settings differ. A scored pilot with the uncorrected rough-cost prefilter improved only seven instructions on the first 12 puzzles and frequently generated longer candidates; it was stopped. The prefilter was then removed in favor of cached exact encoding-cost estimates, and focused unit tests passed. A six-puzzle benchmark with the corrected ranking exceeded the practical runtime budget and was stopped before producing a result. Therefore this experiment is not promoted as a scored improvement. Its main finding is that factor estimates must account for the solver's real encoding costs and already reusable values, and evaluation must control for solver configuration.

### Locally authored candidate-graph union

The value-DAG compactor can now merge producer choices from multiple locally generated, exact-replay-valid programs for the same puzzle. It accepts arithmetic candidates only as a source of value nodes and producer alternatives; it synthesizes a fresh graph, compiles it into the 48-register machine, and accepts only exact simulator replays. No public solution rows or portfolio merge are involved. The default producer selection remains deterministic greedy search. An optional SciPy MILP formulation globally minimizes the number of active intermediate values while enforcing one producer per active value, dependency activation, and acyclicity. If the MILP result cannot compile and replay, the authorial incumbent is retained.

Using the 263,066 native-beam authorial candidate and a locally generated expanded-radix candidate, the greedy union produced no gains on the four hardest puzzles. The MILP found no gain on those same four, but a frozen sample of ten hardest plus ten seeded random puzzles saved 29 instructions (three wins), lowering the full 1,000-puzzle candidate to 263,037. Subsequent 1-second MILP sweeps combined 12 authorial source graphs and lowered the validated full score to 262,167. A 34-source, 1-second pilot then saved 11 instructions across 200 puzzles, and a 3-second pilot saved five more on the same sample. The complete 34-source, 3-second pass reduced the all-puzzle candidate from 261,566 to **261,463** (103 instructions across 50 improved programs) and passed exact validation on all 1,000 puzzles. Compared with the original 263,066 candidate, the full graph-union passes saved 1,603 instructions. A subsequent native beam search (width 48, depth 7, 384 seeds, 512 anchors, 500,000 expansions, candidate slack 3, candidate limit 12, and puzzle beam 8) on eight hardest and eight seeded random puzzles found two shorter programs, saving 37 instructions (`scored_0278`: 110 to 101; `scored_0350`: 98 to 70). The full candidate retained the 261,463 baseline for other puzzles and passed exact validation at **261,426** across all 1,000 puzzles, 136,584 above the 124,842 reference. Reproduce the latest native pass with `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-synthesis-milp-longer-full.csv --output artifacts/authorial-synthesis-native-beam-expanded-pilot.csv --hard-count 8 --random-count 8 --width 48 --depth 7 --seeds 384 --anchors 512 --expansions 500000 --candidate-slack 3 --candidate-limit 12 --target-orders ascending --puzzle-beams 8`. Neither run uses public solution rows.

Follow-up ablations did not improve the 261,426 candidate. A six-run native sweep compared ascending, descending, and balanced-radix target orders with puzzle beam widths 1 and 4 on four hardest plus four seeded random puzzles; it found zero wins in 854.62 seconds. A separate exact-factor search compared 128 and 512 divisor candidates on the same eight-puzzle sampling policy; neither limit produced a strict gain, and each configuration generated candidates no shorter than the incumbent. The reproductions are `python scripts/run_native_beam_pilot.py --baseline artifacts/authorial-synthesis-native-beam-expanded-pilot.csv --output artifacts/authorial-synthesis-native-beam-order-sweep.csv --hard-count 4 --random-count 4 --width 32 --depth 6 --seeds 256 --anchors 384 --expansions 250000 --candidate-slack 3 --candidate-limit 12 --target-orders ascending,descending,balanced-radix-cost --puzzle-beams 1,4` and `python scripts/benchmark_factor_divisor_limit.py --hard-count 4 --random-count 4 --workers 8`. These results reject wider order and factor-catalog sweeps under the tested budgets; a materially different search operator is still needed.

### Input-only target-profile routing

The labeled practice set separates its `independent` family exactly with an input-only profile: at least seven targets and `max(targets) <= 16 * min(targets)`. The predicate achieved 100% precision and recall on the 200 practice puzzles (45 independent cases; no false positives or negatives). It selects 248 scored puzzles, but their hidden family is unknown; the predicate is used only to choose a search budget, never as a label claim. On the existing authorial candidate, these scored puzzles averaged about 348 instructions each, making them a useful focused search group.

An expression-factor-offset solver pass was applied to a fixed sequence of 38 profile-matching scored puzzles, using the current full authorial CSV as the baseline at each stage and retaining only strict replay-valid improvements. Six puzzles improved: `scored_0450` (541 to 531), `scored_0306` (498 to 492), `scored_0762` (523 to 517), `scored_0321` (532 to 526), `scored_0682` (516 to 508), and `scored_0655` (501 to 494). This saved 43 instructions overall and produced a fully replay-validated candidate of **261,383** across all 1,000 puzzles, 136,541 above the 124,842 reference. Reproduce the first stage with `python scripts/run_independent_shape_offsets_pilot.py --baseline artifacts/authorial-synthesis-native-beam-expanded-pilot.csv --output artifacts/authorial-independent-shape-offsets-pilot.csv --hard-count 4 --random-count 4 --workers 8`, then the next hard cases with `python scripts/run_independent_shape_offsets_pilot.py --baseline artifacts/authorial-independent-shape-offsets-pilot.csv --output artifacts/authorial-independent-shape-offsets-next-hard-pilot.csv --hard-count 10 --hard-offset 8 --random-count 0 --workers 8`. Reproduce the final stage with `python scripts/run_independent_shape_offsets_pilot.py --baseline artifacts/authorial-independent-shape-offsets-next-hard-pilot.csv --output artifacts/authorial-independent-shape-offsets-expanded-pilot.csv --hard-count 20 --random-count 0 --workers 8 --exclude-file docs/independent-shape-pilot-exclusions.txt`. Together the three stages tested 38 of the 248 scored target-profile puzzles. The strategy is expensive and has a low hit rate (6/38), so its next extension should prioritize cheaper candidate screening.

Allowing the offset itself to be a generated expression was then attempted on the six winning puzzles. The six workers were stopped after a prolonged run without returning any completed candidate. This is an incomplete runtime probe and has no score result; it is not counted as a failed or successful candidate search.

## Implementation sequence

1. Freeze and record the 124,842 reference score and hashes locally; keep it only for measuring deltas, never as a row source for the authorial output.
2. Add target-order strategies to the existing solver and compare ascending, descending, even/odd, and outside-in orders on the 200-puzzle practice set. Ascending had the lowest measured total, so it remains the default.
3. Prototype a bounded forward/backward value search and a reusable small-constant basis on practice puzzles. Every accepted instruction must obey the actual register/value rules; every final candidate must pass `simulate`.
4. Benchmark on the complete scored set, recording total score, per-puzzle deltas, runtime, and exact configuration. Use the deterministic solver as fallback for any puzzle where search fails.
5. Iterate only on measured bottlenecks. Full objective success requires a solver-generated 1,000-row CSV with score below 124,842 and a complete local validation pass.

## Acceptance criteria

- The authorial generation command has no portfolio inputs and does not copy candidate rows from public submissions.
- All 1,000 programs pass the local exact simulator and CSV constraints.
- The aggregate instruction count is strictly below 124,842.
- The run can be reproduced from documented code, inputs, and parameters.
- Existing unit tests and new search-specific tests pass.

## Current status

The latest fully validated authorial candidate totals **233,024 instructions**
across all 1,000 scored puzzles. The December 16 full DAG-MILP rewrite sweep
saved 941 over its 233,965 baseline. It remains 108,182 above the 124,842
reference; the strict objective is still open.

### Expression-factor offsets

The factor search now has an optional extension for constructions of the form `factor_expression * quotient + offset` and `factor_expression * quotient - offset`, where the factor is a locally generated expression and the offset is a value already held in a register. A synthetic regression test covers both signs. In a controlled six-puzzle pilot on the hardest scored cases, the offset-enabled candidates reduced the incumbent sample total from 3,250 to 3,230 instructions, improving three puzzles by 20 instructions total; the feature-off candidates did not improve that incumbent sample. A four-puzzle practice pilot also improved the selected total by 10 instructions over the feature-off variant. These are pilot measurements, not a full scored result. The full 1,000-puzzle, checkpointed evaluation is implemented in `scripts/run_expression_factor_offsets_scored.py`; it retains the incumbent whenever a candidate is longer and replays every accepted program.

The full checkpointed runner stopped at 142 of 1,000 searches after four workers accumulated more than 8,200 CPU seconds each without advancing the checkpoint. Its preserved partial CSV still contains all 1,000 valid programs and totals 265,976 instructions, but this is not a completed run and is worse than the 263,139 incumbent. A follow-up extension can use a generated shallow expression as the final offset; its synthetic test reduces a two-target fixture from 33 to 25 instructions. The paired scored benchmarks of generated offsets and randomized target orders also exceeded the practical runtime budget, so no full-score improvement is claimed for these experiments. The checkpoint and partial are preserved locally for a future runtime-optimized implementation.

A follow-up regeneration probe tried a lightweight one-seed solver configuration on the ten highest-cost puzzles. It produced no candidate within the measured per-puzzle runtime window and was stopped before scoring; no candidate or gain is claimed. This indicates that parameter-only variants of the current synthesis pipeline are too expensive for useful iterative search on the available CPU. Future work should begin with a cheaper algorithmic search and a small, deterministic ablation before launching a scored sweep.


### Value-DAG compaction

The `ValueDagCompactor` reconstructs a value-level DAG from each authorial program, retains required target dependencies, and schedules operations into the 48 physical registers. Pressure-aware schedules and locally observed alternate producers reduced the full candidate to **263,619**. A bounded pairwise LNS over up to eight producer mutations did not improve that result. A structural scan of an earlier compacted candidate found only 97 duplicate intermediate instructions out of 263,727, leaving limited headroom from value deduplication alone.


#### Direct target-producer rewrites

A further rewrite pass now proposes direct target producers that were not present in the source program. For each computed target, it checks exact addition, subtraction, multiplication, and division relationships among the distinct values already observed in that authorial DAG. Proposals are ranked deterministically by operand depth; cycle checks, register allocation, and exact simulator replay gate acceptance. On a fixed 12-puzzle pilot chosen from the largest compaction gains, seven programs improved, five were unchanged, and the total fell by 13 instructions beyond the existing candidate. The full checkpointed pass processed all 1,000 puzzles and produced a fully replay-validated CSV at **263,391**, 228 below the prior candidate. Each checkpoint preserved the previous incumbent for unprocessed puzzles and was resumable from the frozen source hash. Reproduce the result with `python scripts/run_target_recipe_rewrites.py`.

The two-step extension searches for a missing target operand that can be produced in one operation from two values already observed in the source DAG, then uses that helper in the target's final operation. Helper nodes pass the same cycle, value-limit, register-pressure, and exact replay checks as other candidate producers. On the completed 1,000-puzzle pass, 100 programs improved by up to 10 instructions each, saving 252 total over the direct-rewrite candidate. The fully replay-validated authorial total is now **263,139**, 138,297 above the 124,842 reference. Reproduce or resume the pass with `python scripts/run_two_step_target_recipes.py`; its source is the completed 263,391-instruction direct-rewrite output. The full 68-test suite passes. The independent-authorial objective remains open.

A reverse-expression-anchor regeneration pilot reran the five costliest puzzles with depth 3 and beam width 32, then applied dead-code elimination and two-step target recipes. The regenerated programs were longer on all five cases (by 12, 9, 4, 19, and 8 instructions respectively), so the incumbent was retained for every puzzle. The complete 1,000-row output passed exact replay validation and remained at **263,139**. The pilot took about 15 minutes for five puzzles, so this configuration is not suitable for a broad regeneration pass. Reproduce it with `python scripts/run_reverse_search_pilot.py --limit 5 --depth 3 --beam-width 32`.

A three-operation extension was prototyped by allowing a second new helper before the target operation. It found no improvement in a 35-puzzle pilot (five prior two-step winners and 30 deterministic random puzzles), so that extension was removed instead of promoted to a full run. The two-step candidate remains the best fully measured authorial result.

A reuse-aware dynamic schedule was tested as a separate ablation. At each target choice, it estimates how many remaining targets become one-operation constructions if the candidate target is retained as a live register value; each predicted saving is capped at four instructions. On a deterministic four-puzzle scored sample (two highest-cost incumbent puzzles plus two seeded random puzzles), the default and weighted schedules both totaled **1,181** instructions, with zero wins for the weighted schedule. The existing 263,139-step incumbent totaled 1,176 on that sample. The run took several minutes, so the heuristic is not promoted or expanded; its opt-in parameter defaults to zero. Reproduce with `python scripts/benchmark_dynamic_reuse_order.py`.

### Radix and reverse-anchor history

#### Radix bases and factorization

Against the 270,788-instruction base-128 candidate, this run expanded signed and unsigned positional radices through base 256, with additional bases 320, 384, 512, and 1,024; deterministic Miller–Rabin and Pollard rho supplied exact divisors beyond the integer catalog through 257. It improved the output to **268,704**.

##### Hard-target schedule

A hard-target-first pass reduced the 268,704 candidate to **266,290**. Reproduce it with `python scripts/run_hard_target_schedule.py` using the radix output as baseline.

##### Reverse-anchor construction

A bounded reverse-expression-anchor search shortened `scored_0297` from 207 to 200 instructions, producing a fully replay-validated 1,000-row CSV at **266,283**. Subsequent value-DAG compaction and target-recipe rewrites improved that result further; their measurements are recorded above. No public solution rows were used. Wider/deeper reverse searches were not promoted: depth 4 did not improve the tested puzzle, and a depth-5 full sweep produced no completed puzzle during the measured run. Reproduce the reverse-anchor result with `python scripts/run_reverse_anchor_sample.py` using the 266,290 baseline. The remaining gap to 124,842 is still large and requires materially stronger search.

To reproduce the 268,704-instruction radix candidate, place the scored puzzle CSV at `data/puzzles.csv` and the validated 270,788-instruction candidate at `artifacts/authorial-synthesis-radices-128.csv`. Run `python scripts/run_radix_bases_256.py`, then validate `artifacts/authorial-synthesis-radices-256.csv`. To reproduce the 266,290 baseline, keep that file at `artifacts/authorial-synthesis-radices-256.csv`, run `python scripts/run_hard_target_schedule.py`, and validate `artifacts/authorial-synthesis-hard-target-schedule.csv`. To reproduce the latest 266,283 candidate, keep the 266,290 file as the baseline and run `python scripts/run_reverse_anchor_sample.py`; the output is `artifacts/authorial-synthesis-reverse-anchor-sample.csv`. Generated artifacts are excluded from Git.

Earlier authorial results include the dense-radix reduction from 280,580 to 278,630 and subsequent dead-code elimination to 278,236; a seed-40 shared-factor pass reduced that to 277,691; easy-first target ordering reached 277,478; future-use-aware register retention reached 276,942; and dynamic target scheduling with 40, 16, and 8 constants reached 276,725, 275,314, and 274,642 respectively. On an 80-puzzle benchmark, future-retention saved 136 instructions (30 wins). The 8-constant dynamic schedule saved 27 over the 16-constant incumbent on a deterministic 40-puzzle sample (6 wins), then saved 672 across all 1,000 puzzles. Earlier experiments include a 2,344-instruction reduction below the 280,580 wide-radix result, a 1,261-instruction improvement from 280,580 to 279,319, and balanced signed-radix improving the earlier 317,754 base-128 result by 22,704. Across a 20-puzzle sample, easy-first scheduling saved 21 instructions, hard-first saved six, and ascending or descending numeric order saved none. Reverse-search depth 3 saved eight instructions on an 80-puzzle sample; depth 4 saved none on 12 hard/representative puzzles. Expanding the live-expression dictionary from one to two operations saved five instructions on 20 puzzles. Wider signed windows 3–14 reduced a 40-puzzle sample by only five instructions. These experiments and the modest shared-cone gain do not approach the strict objective. No public solution rows were used to create this authorial candidate.

The depth-2/width-16 configuration with 16 constants and radices capped at 16 generated and validated all 200 practice puzzles for **75,841 instructions**, compared with 164,089 for the previous authorial version. A register-pressure edge case at scored puzzle 168 has a regression test and allocator fix. The next search direction is to retain useful prior targets as factors or offsets for remaining targets, building on the measured gains from adaptive radix synthesis.

## Indexed reverse quotient-lift pilot

A temporary native prototype indexed quotient-lift remainder anchors by their residue modulo each factor. The differential Rust test matched the exhaustive factor/remainder pair set exactly, and all seven native tests passed. However, the change did not improve the authorial candidate: with a low budget, `scored_0744` remained at 542 instructions and took 1.23 seconds versus 0.90 seconds for the unmodified control. A width-one 100,000-expansion run produced a 770-instruction program, so the incumbent was retained. A higher-budget three-puzzle pilot found more complete paths than the prior search but timed out at 90 seconds per puzzle before any full candidate could be validated. The implementation was removed. The full candidate remains **229,041** instructions; see the [pilot note](authorial-indexed-reverse-lift.md).

## Start-only meet-in-the-middle census

A bounded authorial census generated exact arithmetic values from the starting values alone, with expression cost up to three, then checked whether each practice target could be formed by one final operation from two catalog values. Fifteen of 16 `independent`/`mixed` practice puzzles had no hit within seven total operations; the sole hit was on a 49-instruction incumbent puzzle. The catalogs contained 32–4,922 values and the scan took at most 0.22 seconds per puzzle. Because the search produced no promising coverage on the selected hard-family sample, no full compiler was added. See the [pilot note](authorial-start-only-meet-in-middle.md).
