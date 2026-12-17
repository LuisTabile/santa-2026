# Bounded Window Repair Experiment

## Goal

Explore an authorial local program-synthesis operator that replaces a short instruction window with fewer instructions while preserving all observable behavior at that window boundary. This is a new search path toward the strict 124,842-instruction target; it must not use public solution rows or code.

## Research and hypothesis

The calculator is a straight-line register machine, so a short segment can be optimized against its live outputs rather than against the complete puzzle. The hypothesis is that bounded breadth-first synthesis can find shorter ways to recreate values needed after a segment, while also preserving any target hits that would otherwise be lost. This tests local repair independently of whole-program DAG extraction and scheduling.

External methodological context: prior research on this problem separates recipe-graph construction from register allocation and reports local repair as a useful pass. This branch will implement its own boundary contract, state representation, pruning, tests, and experiments. No external code, candidate rows, or solution artifacts are inputs.

## Design

1. Freeze the locally validated 228,425 authorial CSV and official `puzzles.csv`; record hashes before experiments.
2. For a half-open instruction window `[start, stop)`, replay to capture its initial register state and the original state at `stop`.
3. Compute live-out registers by backwards liveness through the suffix. A replacement must reproduce those register values exactly.
4. Track target values already hit before the window and target values hit later in the suffix. The replacement must cover every target whose only original hit is inside the removed window.
5. Run a bounded BFS from the initial window state. Restrict destinations to registers written by the original window plus the first empty register; retain exact legal arithmetic and value-limit rules. Search only depths shorter than the removed segment and enforce a per-window state cap.
6. Apply accepted rewrites sequentially, replaying the complete program after every change. Deterministically rank windows and checkpoint each puzzle.
7. Differential-test boundary preservation against whole-program replay on synthetic fixtures, including overwritten values, target coverage, duplicate register contents, exact division, and cap handling.
8. Pilot on a frozen cost-ranked sample with equal limits, compare total instructions, then validate the entire retained-baseline CSV. Expand only if the pilot produces strict replay-valid savings.

## Risks and bounded scope

Window search is exponential. The first pilot will use windows no longer than five instructions, a small fixed sample, a strict state cap, and a hard runtime limit. Exact boundary equality on live-out registers is sufficient for suffix equivalence; target coverage is monotonic and tracked separately. A timeout or state cap leaves the incumbent unchanged.

## Acceptance

A window rewrite is accepted only when it is shorter, legal, preserves every live-out register value, preserves all target hits needed from the window, and the whole program still passes the reference simulator. A branch-level result is publishable only after a material 1,000-puzzle improvement and full validation. Reaching below 124,842 remains the overarching objective; this pilot alone does not satisfy it.
