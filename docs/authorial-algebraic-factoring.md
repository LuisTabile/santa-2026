# Authorial algebraic factoring

## Question

Can a bounded distributive rewrite reduce the selected register program by
replacing two products and their sum with one shared factor, a synthesized
sum, and one product? For example, `x*y + x*z` can become `x*(y+z)` when all
values remain positive, within the puzzle value limit, and exactly replayable.

## Existing coverage and distinction

`ValueDagCompactor._add_internal_rewrites` currently adds alternative
two-operand producers for an existing DAG value, selected from existing
anchor values. It does not create a new helper value or recognize a
shared-factor relationship between sibling product nodes. Its two-step target
recipe pass can synthesize helpers for target values from a bounded anchor
catalog, so a factoring implementation must avoid merely adding another
version of that target-only recipe search.

The implemented scope is a directed internal-DAG rewrite: find an existing
`+` or `-` producer whose children are `*` producers with a common operand,
synthesize the missing `y+z` or positive `y-z` helper from the unmatched
operands, and attach an alternate producer for the existing sum/difference
value. This applies to internal values and uses the exact DAG relation rather
than a global anchor-pair scan. Two-step target recipes are disabled in the
pilot to isolate the contribution.

## Safety and evaluation

The implementation accepts a rewrite only when the helper is positive and
within `value_limit`, the factored product equals the original value, and the
selected producer dependencies are acyclic. Per-puzzle limits cap product-pair
checks at 10,000, accepted rewrites at 64, and newly synthesized helper nodes
at 32 by default. Existing register allocation and simulator replay remain
the final legality gates.

The deterministic pilot selected the 12 longest programs from the frozen
1,000-puzzle authorial candidate at 229,054 instructions. The pass proposed
rewrites but shortened none: the fallback-preserving output remained at
**229,054** and exact replay validated all 1,000 rows. Focused tests cover sum
and difference factoring, operand direction, unsupported products, helper
value limits, rewrite/helper/pair caps, cycle rejection, and replay. This is a
neutral result, not a scored improvement.

Reproduce the pilot from the repository root with the local scored puzzle and
baseline files present:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_target_structure.py" -v
python scripts/run_distributive_factoring_pilot.py --limit 12 --output artifacts/authorial-distributive-factoring-pilot.csv
```

The code and measured candidates use only authorial local programs; no public
solution rows or imported solution code were used.

## Opportunity-ranked sweep

A follow-up read-only census on the 229,043-instruction authorial candidate
identified 91 one-helper distributive patterns across 61 puzzles. The prior
cost-ranked sample did not overlap those opportunities, which motivated the
explicit-ID selection added to the pilot runner. The runner rejects unknown
IDs, deduplicates repeated selections, and always evaluates selected puzzles
in source dataset order.

The eight requested opportunity IDs were
`scored_0217`, `scored_0932`, `scored_0120`, `scored_0896`, `scored_0397`,
`scored_0349`, `scored_0817`, and `scored_0651`. Under the existing per-puzzle
caps (10,000 producer pairs, 64 rewrites, 32 new helpers), factoring shortened
`scored_0349` and `scored_0397` by one instruction each. The fallback-preserving
full candidate improved from **229,043** to **229,041**, and exact replay
validated all 1,000 rows. This is a locally validated authorial candidate,
not an official Kaggle score.

The runner can reproduce the focused sweep with:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_distributive_factoring_pilot.py" -v
python scripts/run_distributive_factoring_pilot.py --baseline artifacts/authorial-live-range-scheduler-229043.csv --output artifacts/authorial-distributive-factoring-opportunity-sweep.csv --include-id scored_0217 --include-id scored_0932 --include-id scored_0120 --include-id scored_0896 --include-id scored_0397 --include-id scored_0349 --include-id scored_0817 --include-id scored_0651
python -m santa_elf validate data/puzzles.csv artifacts/authorial-distributive-factoring-opportunity-sweep.csv
```
