"""Apply greedy shared-cone DCE to a validated authorial submission."""

import csv
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-dynamic-seed8.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-best-producer-cones.csv")


def read_programs(path: Path):
    """Load submission programs indexed by puzzle ID."""
    with path.open("r", encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def main():
    """Replay each authorial program and select the shorter dependency cone."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_programs(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    selected = []
    saved = 0
    wins = 0
    for index, puzzle in enumerate(puzzles, start=1):
        original = baseline[puzzle.puzzle_id]
        simulate(puzzle, original)
        candidate = DeadCodeEliminator.optimize(
            puzzle,
            original,
            strategy="greedy-cone",
        )
        simulate(puzzle, candidate)
        if len(candidate) < len(original):
            selected.append((puzzle.puzzle_id, candidate))
            saved += len(original) - len(candidate)
            wins += 1
        else:
            selected.append((puzzle.puzzle_id, original))
        if index % 25 == 0:
            write_submission(OUTPUT_PATH, selected + [
                (remaining.puzzle_id, baseline[remaining.puzzle_id])
                for remaining in puzzles[index:]
            ])
            print(f"completed={index}/{len(puzzles)} saved={saved} wins={wins}", flush=True)

    write_submission(OUTPUT_PATH, selected)
    print(f"total_saved={saved} wins={wins} output={OUTPUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
