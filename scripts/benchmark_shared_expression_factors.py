"""Benchmark reusable start-expression factors on a fixed practice sample."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/practice_puzzles.csv")
BASELINE_PATH = Path("artifacts/practice-authorial-adaptive-radix.csv")
SAMPLE_IDS = (
    "practice_0059",
    "practice_0152",
    "practice_0019",
    "practice_0145",
    "practice_0106",
    "practice_0101",
)
WORKERS = 4
SHARED_EXPRESSION_LIMITS = (1, 2)


def read_submission(path: Path) -> dict[str, list]:
    """Load a submission indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, int, int]:
    """Generate and replay one practice candidate at a given seed budget."""
    puzzle, factor_limit = job
    seed_limit = min(
        8,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        initial_expression_cost=2,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
        include_starting_value_radices=True,
    ).solve(
        puzzle,
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
        shared_expression_factor_limit=factor_limit,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, factor_limit, len(candidate)


def main() -> None:
    """Compare factor budgets against the incumbent on a targeted sample."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the practice puzzle set")

    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if not set(SAMPLE_IDS).issubset(puzzle_by_id):
        raise ValueError("Benchmark sample contains an unknown practice puzzle ID")
    sample = [puzzle_by_id[puzzle_id] for puzzle_id in SAMPLE_IDS]
    print(f"sample={len(sample)} targeted_shared_factor_puzzles", flush=True)

    results: dict[tuple[str, int], int] = {}
    jobs = [
        (puzzle, factor_limit)
        for puzzle in sample
        for factor_limit in SHARED_EXPRESSION_LIMITS
    ]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(solve_one, job): job for job in jobs}
        for completed, future in enumerate(as_completed(futures), 1):
            puzzle_id, factor_limit, length = future.result()
            results[puzzle_id, factor_limit] = length
            print(
                f"completed={completed}/{len(jobs)} limit={factor_limit} "
                f"puzzle={puzzle_id} candidate={length} "
                f"baseline={len(baseline[puzzle_id])}",
                flush=True,
            )

    baseline_score = sum(len(baseline[puzzle.puzzle_id]) for puzzle in sample)
    for factor_limit in SHARED_EXPRESSION_LIMITS:
        selected = {
            puzzle.puzzle_id: min(
                len(baseline[puzzle.puzzle_id]),
                results[puzzle.puzzle_id, factor_limit],
            )
            for puzzle in sample
        }
        score = sum(selected.values())
        wins = sum(
            selected[puzzle.puzzle_id] < len(baseline[puzzle.puzzle_id])
            for puzzle in sample
        )
        print(
            f"limit={factor_limit} baseline={baseline_score} selected={score} "
            f"saved={baseline_score - score} wins={wins}",
            flush=True,
        )


if __name__ == "__main__":
    main()
