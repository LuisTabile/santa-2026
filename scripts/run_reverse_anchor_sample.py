"""Apply a bounded authorial reverse-anchor search to a fixed puzzle sample."""

import csv
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-hard-target-schedule.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-reverse-anchor-sample.csv")
SAMPLE_IDS = ("scored_0297",)


def read_submission(path: Path) -> dict[str, list]:
    """Load a submission as a mapping from puzzle ID to instructions."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(puzzle):
    """Build and validate a candidate with bounded reverse expression anchors."""
    seed_limit = min(
        8,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=3,
        reverse_beam_width=32,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
        include_starting_value_radices=True,
        include_reverse_expression_anchors=True,
    ).solve(
        puzzle,
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return candidate


def main() -> None:
    """Retain the shorter program per puzzle and validate the complete result."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    best_by_id = dict(baseline)
    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    for puzzle_id in SAMPLE_IDS:
        puzzle = puzzle_by_id[puzzle_id]
        candidate = solve_one(puzzle)
        if len(candidate) < len(best_by_id[puzzle_id]):
            best_by_id[puzzle_id] = candidate
        print(
            f"{puzzle_id}: baseline={len(baseline[puzzle_id])} "
            f"candidate={len(candidate)} selected={len(best_by_id[puzzle_id])}",
            flush=True,
        )

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, best_by_id[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    score = sum(map(len, best_by_id.values()))
    for puzzle in puzzles:
        simulate(puzzle, best_by_id[puzzle.puzzle_id])
    print(f"FULL_AUTHORIAL_REVERSE_ANCHOR_SAMPLE_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
