"""Measure generated expression offsets on a fixed scored puzzle sample."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
INCUMBENT_PATH = Path("artifacts/authorial-synthesis-reverse-anchor-sample.csv")
SAMPLE_IDS = ("scored_0027", "scored_0054", "scored_0450", "scored_0129")
WORKERS = 4
SEED_LIMIT = 8


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, bool, int]:
    """Build and replay one puzzle with the expression-offset option toggled."""
    puzzle, expression_offsets = job
    seed_limit = min(
        SEED_LIMIT,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        initial_expression_cost=3,
        persistent_expression_cost=2,
        expression_factor_search=True,
        expression_factor_offsets=True,
        expression_factor_expression_offsets=expression_offsets,
        preserve_future_values=True,
        include_starting_value_radices=True,
    ).solve(
        puzzle,
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, expression_offsets, len(candidate)


def main() -> None:
    """Compare both offset variants on the same previously improved puzzles."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(INCUMBENT_PATH)
    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if set(incumbent) != set(puzzle_by_id):
        raise ValueError("Incumbent IDs do not match the scored puzzle set")
    if not set(SAMPLE_IDS).issubset(puzzle_by_id):
        raise ValueError("Sample IDs do not match the scored puzzle set")
    sample = [puzzle_by_id[puzzle_id] for puzzle_id in SAMPLE_IDS]
    jobs = [(puzzle, flag) for puzzle in sample for flag in (False, True)]
    results: dict[tuple[str, bool], int] = {}
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), 1):
            puzzle_id, flag, length = future.result()
            results[puzzle_id, flag] = length
            print(
                f"{completed}/{len(jobs)} {puzzle_id} "
                f"expression_offsets={flag} candidate={length} "
                f"incumbent={len(incumbent[puzzle_id])}",
                flush=True,
            )

    for flag in (False, True):
        selected = {
            puzzle.puzzle_id: min(
                len(incumbent[puzzle.puzzle_id]),
                results[puzzle.puzzle_id, flag],
            )
            for puzzle in sample
        }
        score = sum(selected.values())
        incumbent_score = sum(len(incumbent[puzzle.puzzle_id]) for puzzle in sample)
        wins = sum(
            selected[puzzle.puzzle_id] < len(incumbent[puzzle.puzzle_id])
            for puzzle in sample
        )
        print(
            f"EXPRESSION_OFFSETS={flag} selected_score={score} "
            f"saved={incumbent_score - score} wins={wins}",
            flush=True,
        )


if __name__ == "__main__":
    main()
