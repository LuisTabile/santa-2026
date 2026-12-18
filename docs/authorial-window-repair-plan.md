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

## Implementation and verification

The local search reads a valid program trace once per puzzle and tests adjacent instruction pairs. It calculates register values needed by the suffix, tracks target hits before, inside, and after each window, and enumerates legal single-instruction replacements. Larger windows can use the bounded BFS implementation, but the scored sweep used pairs only. A candidate replacement is accepted only after replaying the complete resulting program. Per-puzzle edits are strictly shorter, so the candidate cannot regress.

The sweep exhaustively checked all adjacent pairs in the cost-ranked 1,000-puzzle sample, restarting each puzzle after an accepted repair, with at most 10 accepted rewrites per puzzle. It tested **268,662 windows** and accepted **416 rewrites**. Starting from the independently validated **228,311** candidate, it saved **424 instructions**, producing a full replay-validated candidate of **227,887**. This remains **103,045 above** the 124,842 reference; the overarching objective is still unmet. No public solution rows or code were used.

### Frozen input and outputs

- Official puzzle CSV SHA-256: `B0C70D849ECA078A0E1CF9A4F7B47FD40B7435663F6F84DE6725F84724500428`
- Authorial 228,311 baseline SHA-256: `3DEE40C101C47B5CF03B5B972248F93EBC0DF40D760C444368DE36C6AC8E5FCE`
- Candidate SHA-256: `B6B46D02A8746A0D0300F5EE5DFDAD2FD11BA580E63D6839E49B10BC017371CC`
- Candidate artifact: `artifacts/authorial-window-repair-full.csv` (ignored local output)

Reproduce the exact full-data run from the repository root:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_window_repair_pilot.py `
  --puzzles data/puzzles.csv `
  --baseline artifacts/authorial-window-repair-baseline-228311.csv `
  --output artifacts/authorial-window-repair-full.csv `
  --sample-count 1000 `
  --max-window 2 `
  --window-budget 10000 `
  --max-states 4000 `
  --max-rewrites 10
python -m santa_elf validate data/puzzles.csv artifacts/authorial-window-repair-full.csv
```

Verification at the first pilot checkpoint: all **154 repository tests passed** in 298.90 seconds, `compileall` passed for `src`, `tests`, and `scripts`, and the official validator confirmed all 1,000 programs at 227,887 instructions. The higher-cap continuation below was separately validated after these checks.

## Rewrite-cap continuation

The first full sweep accepted 416 rewrites across 136 puzzles. Nine puzzles reached the per-puzzle cap of 10 accepted rewrites, including cases with remaining adjacent-pair candidates. To test whether the cap truncated useful work, the exhaustive pair sweep was rerun on all 1,000 rows from the 227,887 candidate with `--max-rewrites 50`, `--window-budget 10000`, and the same exact replay gate. It shortened six puzzles by a further 59 instructions, reaching **227,828**. The final CSV passed the official validator for all 1,000 programs. This brings the total branch reduction from 228,311 to 227,828 to **483 instructions**. It remains **102,986 above** the 124,842 authorial target; this continuation does not meet the target or warrant merging the branch.

Reproduce the continuation from the previous full-pilot artifact:

```powershell
$env:PYTHONPATH = "src"
python scripts/run_window_repair_pilot.py `
  --puzzles data/puzzles.csv `
  --baseline artifacts/authorial-window-repair-full.csv `
  --output artifacts/authorial-window-repair-continuation.csv `
  --sample-count 1000 `
  --max-window 2 `
  --window-budget 10000 `
  --max-states 4000 `
  --max-rewrites 50
python -m santa_elf validate data/puzzles.csv artifacts/authorial-window-repair-continuation.csv
```

- Previous candidate SHA-256: `B6B46D02A8746A0D0300F5EE5DFDAD2FD11BA580E63D6839E49B10BC017371CC`
- Continuation candidate SHA-256: `4172CB5E2B523A902AEC793C71C987DB82F0B193955CE31A718102ACD91F9B41`
- Continuation artifact: `artifacts/authorial-window-repair-continuation.csv` (ignored local output)
- Result: 227,887 → **227,828**, saving 59 instructions across six puzzles; all 1,000 programs replay-validated.
