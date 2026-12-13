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

    previous = read_submission(OUTPUT_PATH) if OUTPUT_PATH.exists() else {}
    if previous and set(previous) != set(baseline):
        raise ValueError("Previous output IDs do not match the scored puzzle set")
    for puzzle in puzzles:
        if previous:
            simulate(puzzle, previous[puzzle.puzzle_id])

    selected = {
        puzzle.puzzle_id: min(
            (baseline[puzzle.puzzle_id], previous[puzzle.puzzle_id])
            if previous
            else (baseline[puzzle.puzzle_id],),
            key=len,
        )
        for puzzle in puzzles
    }

    for index, puzzle in enumerate(puzzles, start=1):
        original = baseline[puzzle.puzzle_id]
        simulate(puzzle, original)
        candidate = ValueDagCompactor.optimize(puzzle, original)
        simulate(puzzle, candidate)
        if len(candidate) < len(selected[puzzle.puzzle_id]):
            selected[puzzle.puzzle_id] = candidate
        if index % 100 == 0:
            write_submission(
                OUTPUT_PATH,
                [(item.puzzle_id, selected[item.puzzle_id]) for item in puzzles],
            )
            saved = sum(
                len(baseline[item.puzzle_id]) - len(selected[item.puzzle_id])
                for item in puzzles
            )
            wins = sum(
                len(selected[item.puzzle_id]) < len(baseline[item.puzzle_id])
                for item in puzzles
            )
            print(f"completed={index}/1000 saved={saved} wins={wins}", flush=True)

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    total = sum(len(program) for program in selected.values())
    saved = sum(
        len(baseline[puzzle.puzzle_id]) - len(selected[puzzle.puzzle_id])
        for puzzle in puzzles
    )
    wins = sum(
        len(selected[puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id])
        for puzzle in puzzles
    )
    print(f"VALUE_DAG_COMPACTOR_SCORE={total} saved={saved} wins={wins}", flush=True)


if __name__ == "__main__":
    main()
