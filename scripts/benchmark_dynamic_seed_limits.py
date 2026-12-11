"""Compare seeded constant-basis sizes with the dynamic target schedule."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-dynamic-order.csv")
SAMPLE_SIZE = 40
HARD_COUNT = 20
SEED_LIMITS = (16, 24, 32, 40)


def read_programs(path: Path):
    """Load submission programs indexed by puzzle ID."""
    with path.open("r", encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Generate and validate one candidate for the requested seed limit."""
    puzzle, requested_limit = job
    seed_limit = min(
        requested_limit,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        preserve_future_values=True,
    ).solve(
        puzzle,
        target_order=_easy_first_target_order(puzzle.targets),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
        dynamic_order=True,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate)
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, requested_limit, len(candidate)


def main():
    """Report best-of-incumbent totals for each constant basis size."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_programs(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    ranked = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)
    hard = ranked[:HARD_COUNT]
    remaining = [puzzle for puzzle in puzzles if puzzle not in hard]
    sample = hard + random.Random(2026).sample(remaining, SAMPLE_SIZE - len(hard))
    baseline_score = sum(len(baseline[puzzle.puzzle_id]) for puzzle in sample)
    print(f"sample={len(sample)} hard={len(hard)} baseline={baseline_score}", flush=True)

    for requested_limit in SEED_LIMITS:
        with ProcessPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(
                    solve_one,
                    ((puzzle, requested_limit) for puzzle in sample),
                    chunksize=1,
                )
            )
        selected_score = sum(
            min(length, len(baseline[puzzle_id]))
            for puzzle_id, _, length in results
        )
        wins = sum(
            length < len(baseline[puzzle_id])
            for puzzle_id, _, length in results
        )
        print(
            f"seed_limit={requested_limit} candidate={selected_score} "
            f"saved={baseline_score-selected_score} wins={wins}",
            flush=True,
        )


if __name__ == "__main__":
    main()
