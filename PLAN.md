# Santa 2026 Solution Plan

## Objective
Build a reproducible, rule-compliant solver for all 1,000 scored puzzles in Kaggle's Santa 2026 - The Elf Calculator competition and produce a validated UTF-8 CSV submission.

## Confirmed competition requirements
- Input: `puzzles.csv` with IDs `scored_0001` through `scored_1000`, ordered positive integer starting values, sorted positive integer targets, a per-puzzle `value_limit`, and 48 registers.
- Program: JSON array of four-element instructions `[operator, source_a, source_b, destination]` using `+`, `-`, `*`, `/`; register indices are 0..47 and sources must be defined.
- Arithmetic: every register value is a positive integer no greater than `value_limit`; subtraction must remain positive; division must be exact. Reads happen before writes, so overwriting a source is legal. Repeated sources are legal.
- Coverage: every target must occur in a register at least once. Initial values count. Later overwrites do not remove coverage.
- Limits: at most 4,096 instructions and 131,072 UTF-8 bytes per `program` cell. Every instruction counts, including redundant instructions.
- Submission: UTF-8 CSV with exactly `id,program`, all scored IDs exactly once. Minimize total instruction count.
- Entry deadline: January 21, 2027; final submission deadline: January 28, 2027, at 11:59 PM UTC (per current competition page).
- Competition entry is acceptance of a legally binding agreement. The user must perform the Join/acceptance action.

## Implementation plan
1. Create an isolated `santa-2026` repository and keep all competition work under this task folder.
2. Add a documented Python package for strict puzzle/submission parsing, arithmetic program simulation, solver strategies, and CSV generation.
3. Establish a correct baseline solver that replays the official sample programs when available, then improve instruction counts through dynamic programming/search and puzzle-family analysis.
4. Build an independent validator that checks every instruction, register/value bound, target coverage, row identity, CSV encoding/schema, and Kaggle size limits; report per-puzzle and aggregate scores.
5. Add unit, property-style, and end-to-end tests for arithmetic edge cases, overwrite behavior, malformed inputs, solver coverage, and submission round trips.
6. Benchmark candidate strategies on practice puzzles and compare against the official sample baseline; retain reproducible metrics and deterministic seeds.
7. Generate and validate the scored submission only after the official data files are available locally.
8. Document setup, commands, strategy, validation evidence, and remaining submission steps in English.

## Data and entry dependency
The Kaggle Data page currently requires competition entry to access `puzzles.csv`, `practice_puzzles.csv`, and `sample_submission.csv`. The user must review and accept the competition's binding rules in the browser before those files can be fetched from Kaggle. Until then, implementation and tests will use synthetic fixtures and publicly visible format/rule information; no final scored submission can be claimed.

## Acceptance criteria
- Every source file and code-facing document is in English.
- A deterministic command can solve/validate all available puzzles and write the required CSV.
- Tests cover rule semantics and malformed submissions.
- The official scored dataset is solved with all 1,000 IDs exactly once, all limits satisfied, and every target covered.
- Each change is committed with a semantic English commit message and the configured user remains the only author.
