"""Evaluate a bounded reverse-expression search on the costliest puzzles."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)


PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-two-step-recipes.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-reverse-search-pilot.csv")


def read_submission(path: Path) -> dict[str, list]:
    """Load programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_puzzle(puzzle, *, depth: int, beam_width: int) -> list:
    """Generate and replay a candidate using reverse expression anchors."""
    seed_limit = min(
        8,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=depth,
        reverse_beam_width=beam_width,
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
    candidate = ValueDagCompactor.optimize(
        puzzle,
        candidate,
        search_two_step_target_recipes=True,
    )
    simulate(puzzle, candidate)
    return candidate


def parse_args() -> argparse.Namespace:
    """Parse bounded pilot parameters."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=10, help="Number of hardest puzzles to search")
    parser.add_argument("--depth", type=int, default=3, help="Reverse search depth")
    parser.add_argument("--beam-width", type=int, default=32, help="Reverse search beam width")
    return parser.parse_args()


def main() -> None:
    """Retain only strict improvements and validate the complete output."""
    args = parse_args()
    if args.limit < 1 or args.depth < 1 or args.beam_width < 1:
        raise ValueError("Limit, depth, and beam width must be positive")

    puzzles = load_puzzles(PUZZLES_PATH)
    source = read_submission(BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(source) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, BASELINE_PATH)

    selected = dict(source)
    hardest = sorted(puzzles, key=lambda puzzle: len(source[puzzle.puzzle_id]), reverse=True)
    for puzzle in hardest[: args.limit]:
        candidate = solve_puzzle(puzzle, depth=args.depth, beam_width=args.beam_width)
        incumbent = source[puzzle.puzzle_id]
        if len(candidate) < len(incumbent):
            selected[puzzle.puzzle_id] = candidate
        print(
            f"{puzzle.puzzle_id}: baseline={len(incumbent)} "
            f"candidate={len(candidate)} selected={len(selected[puzzle.puzzle_id])}",
            flush=True,
        )

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, score = validate_submission(puzzles, OUTPUT_PATH)
    print(f"REVERSE_SEARCH_PILOT_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
