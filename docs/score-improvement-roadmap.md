# Score Improvement Roadmap

## Objective

The current local public portfolio is **124,156 instructions**, selected from replay-validated puzzle programs. A new candidate must pass exact replay on all 1,000 scored puzzles and finish strictly below 124,156 before it is eligible for integration. Lower is better because Kaggle sums all puzzle instruction counts. The competition's [official evaluation page](https://www.kaggle.com/competitions/santa-2026/overview/evaluation) defines the score and validity conditions.

A Kaggle discussion currently reports a 123,964 score, 192 below the local portfolio. Treat this as an aspirational report rather than a verified comparison until its actual programs are available and replayed: [competition discussion](https://www.kaggle.com/competitions/santa-2026/discussion).

## Evidence

- The latest public-lineage merge, Ishan Karnick dataset version 2271 (December 21, 2026), selected 335 shorter programs and reduced the local score by 686, from 124,842 to **124,156**. All 1,000 merged rows pass the repository simulator. The experiment has been merged as PR #17; see [its result report](public-frontier-v2271-results.md).
- The pinned Triwalk engine spent 30 seconds on each of the four longest rows and found no strict improvements. Its full fallback stayed at the older 124,842 incumbent. Increasing the same search budget without changing the proposal mechanism is not justified.
- Ishan v1304 and GoodPJW v82 snapshots selected no programs against the older 124,842 incumbent. Snapshot freshness alone does not imply complementarity.
- Authorial input-only solvers remain well above the public portfolio. Continue them as independent research, and measure any competitive contribution against the fixed public baseline.

## Parallel workstreams

### Public portfolio complementarity

Search genuinely new public lineages, checkpoints, and polished frontiers. Compare each source against the current 124,156 incumbent, preserve source attribution and licenses, and replay every selected row. Favor sources that win on distinct puzzle structures rather than those with a lower headline score but duplicated wins.

**Pilot gate:** freeze a 50-row hard set consisting of the 20 longest current programs plus 30 deterministic rows sampled from ranks 21–150. Require at least 20 strict wins and 50 instructions saved with zero regressions on that set. Then run a separate 50-row stratified set spanning start counts and target counts. Only candidates that pass both pilots proceed to full portfolio construction.

### Authorial algorithm research

Keep candidate discovery input-only. Analyze exact target dependencies, recurring factor and quotient structures, and register pressure in high-cost rows. Pick one new proposal mechanism per branch and compare it against the same frozen sets. Do not retune a failed method without a changed mechanism and a testable reason it should now find improvements.

**Pilot gate:** require at least 10 wins and 25 saved instructions on the 50-row hard set, exact replay, and no per-puzzle regressions before a full-dataset run. Report authorial results separately from public portfolio selection.

### Search instrumentation

For each experiment, freeze puzzle IDs, incumbent hash, seed, time budget, and toolchain. Record proposal counts, strict improvements by move family, accepted ties, runtime, score delta, wins/ties/losses, and replay validity. Checkpoint long runs.

## Acceptance and branch policy

1. Start each experiment from the current 124,156 incumbent on a separate branch.
2. Commit the plan and freeze evaluation inputs before running the experiment.
3. Stop if a pilot misses its gate. Record the no-go and do not commit non-improving generated program artifacts.
4. For a promising pilot, build a candidate for all 1,000 puzzles and validate it with the independent simulator.
5. A result is merge-worthy only if its complete replay-valid score is strictly below 124,156. A tie is not an improvement.
6. Preserve third-party provenance and licenses, document exact reproduction steps, then open a PR and merge after the meaningful gain is reviewable.

## Research priorities

1. Continue public-lineage complementarity from the new 124,156 frontier; this has the clearest near-term route to distributed score reductions.
2. Analyze the high-cost tail for arithmetic motifs missed by current public solutions.
3. Continue authorial synthesis in separate gated experiments as a research contribution.
4. Increase compute only after a changed search mechanism produces wins on the frozen pilot.
