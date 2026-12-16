# Authorial Shared-Value Lookahead Experiment

## Research question

Can a small set of non-target arithmetic values be selected jointly because
their one-time construction cost is offset by use across several targets?

This differs from the existing approaches in three ways:

- Dynamic target scheduling changes which required target is constructed next;
  this experiment chooses optional helper values before target construction.
- Seed and expression-factor options add constants or factors with a fixed
  per-target solver policy; this experiment scores each helper by aggregate
  exact construction cost and target reuse.
- Native puzzle beams search alternative target paths and puzzle candidates;
  this lookahead searches sets of shared helpers in the value DAG.

Existing two-step target recipes already add local helper alternatives. The
new question is whether a bounded joint selection of helpers can identify
cross-target amortization that the local producer search misses.

## Proposed bounded method

1. Extract a value DAG only from local authorial candidates and retain exact
   simulator validation as the source of truth.
2. Generate candidate non-target values from legal arithmetic complements of
   targets and available DAG anchors. Keep only candidates with at least two
   distinct target uses and a bounded number of legal DAG producers.
3. Estimate each helper's exact incremental construction cost from its
   cheapest acyclic producer cone. Estimate future savings by comparing the
   selected targets' current cheapest producer cones with routes that use that
   helper. Deduplicate shared ancestors in both calculations.
4. Use a deterministic beam over helper subsets, ranked by aggregate net
   savings and bounded by explicit candidate, beam, and combination limits.
   Evaluate complete beam states with the existing graph selector, register
   compiler, and reference simulator; retain only strictly shorter programs.
5. Start with one small scored-puzzle pilot. Do not expand to more puzzles
   unless it produces useful candidate combinations within a practical CPU
   budget.

The first measurement will be a candidate-opportunity census on a fixed small
sample from the 229,054-instruction authorial candidate, with at most 64
anchors, 128 helper candidates per puzzle, and 32 helper pairs evaluated per
puzzle. This census will record helper fanout, exact producer-cone cost, and
net estimated savings before any code is integrated into the solver.

No public candidate rows or program code are inputs. The latest baseline and
the two additional source CSVs are local authorial artifacts. Any accepted
full candidate must pass exact replay validation for all 1,000 puzzles.

## Bounded opportunity census

The first census used the four highest-cost puzzles in the 229,054 baseline:
`scored_0744` (542 instructions), `scored_0051` (539), `scored_0729` (533),
and `scored_0218` (531). The graph combined the baseline with two local
authorial sources, independently validated at 237,191 and 233,024
instructions. For each puzzle, anchors were capped at 64; candidate helper
values were capped at 128; the search evaluated all single-helper subsets and
pairs from the top 16 ranked helpers (248 subsets per puzzle, 992 total).

The census found 699, 613, 716, and 650 helper values, respectively, each
with routes to at least two distinct targets. Exact arithmetic and
`value_limit` checks gated helper producers and target routes. The existing DAG
selector rejected cyclic choices and counted unique retained dependency nodes,
so shared ancestors were charged once. None of the 992 subsets had a positive
net saving in this exact DAG operation count. Since no subset passed this
pre-compile gate, no register compilation or candidate replay was attempted.
The bounded census took 9.698 seconds.

The unchanged baseline passed the repository validator across all 1,000
puzzles at **229,054** instructions, 104,212 above the 124,842 reference. This
is a neutral result for the tested helper family and budget; it does not rule
out helpers with deeper constructions, broader anchor sets, or a different
cost model. No code was retained and the authorial objective remains open.
