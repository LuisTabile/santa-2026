# Complementary DAG search after local window repair

## Objective

Test whether the current 227,828-instruction authorial candidate can benefit
from producer alternatives discovered in earlier local graph experiments. The
full target remains a complete, independently generated, replay-valid result
strictly below 124,842 instructions.

## Evidence and hypothesis

The pressure-ranked producer experiment started from a 229,041 candidate and
shortened 41 puzzles by 616 instructions through alternate DAG producers and
bounded register scheduling. A separate adjacent-pair window-repair experiment
reduced a different candidate lineage to 227,828. The two methods make changes
in different representations: instruction-level exact rewrites and
value-level producer recombination. This pilot tests whether the newer
instruction-repaired programs still have cheaper producers available in the
older authorial graph sources.

## Frozen inputs

- Baseline: `artifacts/authorial-window-repair-continuation.csv`.
- Baseline exact score: 227,828 across 1,000 puzzles.
- Baseline SHA-256: `4172CB5E2B523A902AEC793C71C987DB82F0B193955CE31A718102ACD91F9B41`.
- Local alternate graphs: the 229,041 schedule checkpoint, a 237,191 local
  graph-union candidate, and a 233,024 local MILP rewrite candidate.
- Sample: the 41 fixed producer-pressure opportunity puzzles from the prior
  experiment. No public solution rows or source code are used.

## Method

Use the existing authorial candidate-graph optimizer with greedy producer
selection, up to four producer alternatives, schedule beam width 4, 64 states
per layer, eight workers, and one rewrite round. It may use only the frozen
local authorial sources and official puzzle data. Each accepted program must
be strictly shorter and pass the reference simulator; the full fallback
candidate is validated at completion.

Continue this experiment only if the pilot saves at least 25 instructions
across at least two puzzles. A neutral result will be recorded as a conclusion
about this source family and sample. No PR or merge is planned for a neutral
experiment.

## Result

All 41 frozen puzzles completed in 607.05 seconds. Four programs shortened:
`scored_0036` (438 to 435), `scored_0493` (464 to 462), `scored_0636` (489 to
484), and `scored_0771` (504 to 499). The total fell by 15 instructions, from
227,828 to **227,813**. Independent exact replay validated all 1,000 rows. The
candidate SHA-256 is
`3DAC91AB64435D24E996B002399B0E496A12778BDC8C9FAD33FCD496D35C0660`.

The gain is real but below the pre-registered 25-instruction expansion gate.

### Two-case census follow-up

The post-run structural census identified two rows with one theoretical
operation of producer-DAG savings (`scored_0532` and `scored_0367`). Both were
run through the same optimizer settings as a focused follow-up. Neither
program changed. The complete 1,000-row fallback CSV therefore remains at
227,813 instructions, with SHA-256
`3DAC91AB64435D24E996B002399B0E496A12778BDC8C9FAD33FCD496D35C0660`.
Independent reference validation passed for all 1,000 programs. This closes
the remaining census opportunities for this source family without meeting
the expansion gate.

A post-run structural census over all 1,000 puzzles found only two positive
two-producer DAG mutations under the same four sources, each with one
theoretical operation of saving (`scored_0532` and `scored_0367`); no single
producer mutation reduced the DAG operation count. This source family does not
justify a full scored-set expansion. Keep the validated artifact as an
authorial checkpoint and continue with a different search neighborhood.

## Frozen sample

The 41 puzzle IDs are `scored_0446`, `scored_0075`, `scored_0370`,
`scored_0865`, `scored_0123`, `scored_0527`, `scored_0771`, `scored_0636`,
`scored_0493`, `scored_0036`, `scored_0848`, `scored_0306`, `scored_0655`,
`scored_0182`, `scored_0413`, `scored_0384`, `scored_0936`, `scored_0206`,
`scored_0484`, `scored_0408`, `scored_0275`, `scored_0505`, `scored_0351`,
`scored_0407`, `scored_0935`, `scored_0534`, `scored_0420`, `scored_0517`,
`scored_0860`, `scored_0791`, `scored_0154`, `scored_0099`, `scored_0415`,
`scored_0643`, `scored_0826`, `scored_0640`, `scored_0265`, `scored_0506`,
`scored_0894`, `scored_0245`, and `scored_0395`.

## Reproduction

With the frozen local CSVs present under `artifacts/`:

```powershell
python scripts/run_authorial_candidate_graph_pilot.py `
  --baseline artifacts/authorial-window-repair-continuation.csv `
  --alternate artifacts/authorial-live-range-scheduler-229041.csv `
  --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv `
  --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv `
  --output artifacts/authorial-repair-dag-complementarity.csv `
  --strategy greedy --schedule-beam-width 4 `
  --schedule-layer-state-limit 64 --producer-search-limit 4 --workers 8 `
  --include-id scored_0446 --include-id scored_0075 --include-id scored_0370 `
  --include-id scored_0865 --include-id scored_0123 --include-id scored_0527 `
  --include-id scored_0771 --include-id scored_0636 --include-id scored_0493 `
  --include-id scored_0036 --include-id scored_0848 --include-id scored_0306 `
  --include-id scored_0655 --include-id scored_0182 --include-id scored_0413 `
  --include-id scored_0384 --include-id scored_0936 --include-id scored_0206 `
  --include-id scored_0484 --include-id scored_0408 --include-id scored_0275 `
  --include-id scored_0505 --include-id scored_0351 --include-id scored_0407 `
  --include-id scored_0935 --include-id scored_0534 --include-id scored_0420 `
  --include-id scored_0517 --include-id scored_0860 --include-id scored_0791 `
  --include-id scored_0154 --include-id scored_0099 --include-id scored_0415 `
  --include-id scored_0643 --include-id scored_0826 --include-id scored_0640 `
  --include-id scored_0265 --include-id scored_0506 --include-id scored_0894 `
  --include-id scored_0245 --include-id scored_0395
python -m santa_elf validate data/puzzles.csv `
  artifacts/authorial-repair-dag-complementarity.csv

python scripts/run_authorial_candidate_graph_pilot.py `
  --baseline artifacts/authorial-repair-dag-complementarity.csv `
  --alternate artifacts/authorial-live-range-scheduler-229041.csv `
  --alternate artifacts/authorial-graph-union-alllocal-full-20261290.csv `
  --alternate artifacts/authorial-graph-milp-rewrite-full-seed20261274.csv `
  --output artifacts/authorial-repair-dag-complementarity-census-followup.csv `
  --strategy greedy --schedule-beam-width 4 `
  --schedule-layer-state-limit 64 --producer-search-limit 4 --workers 2 `
  --include-id scored_0532 --include-id scored_0367
python -m santa_elf validate data/puzzles.csv `
  artifacts/authorial-repair-dag-complementarity-census-followup.csv
```
