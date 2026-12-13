"""Compact authorial programs by sharing equal intermediate values."""

import csv
from pathlib import Path

from santa_elf.optimizer import ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path(
    "artifacts/authorial-synthesis-expression-factor-offsets.partial.csv"
)
OUTPUT_PATH = Path("artifacts/authorial-synthesis-value-dag-compacted.csv")


def read_submission(path: Path) -> dict[str, list]:
    """Load candidate programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def main() -> None:
    """Compact and replay every program, retaining only strict improvements."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    selected = []
    saved = 0
    wins = 0
    for index, puzzle in enumerate(puzzles, start=1):
        original = baseline[puzzle.puzzle_id]
        simulate(puzzle, original)
        candidate = ValueDagCompactor.optimize(puzzle, original)
        simulate(puzzle, candidate)
        if len(candidate) < len(original):
            selected.append((puzzle.puzzle_id, candidate))
            saved += len(original) - len(candidate)
            wins += 1
        else:
            selected.append((puzzle.puzzle_id, original))
        if index % 100 == 0:
            write_submission(OUTPUT_PATH, selected + [
                (remaining.puzzle_id, baseline[remaining.puzzle_id])
                for remaining in puzzles[index:]
            ])
            print(f"completed={index}/1000 saved={saved} wins={wins}", flush=True)

    write_submission(OUTPUT_PATH, selected)
    total = sum(len(program) for _, program in selected)
    print(f"VALUE_DAG_COMPACTOR_SCORE={total} saved={saved} wins={wins}", flush=True)


if __name__ == "__main__":
    main()
