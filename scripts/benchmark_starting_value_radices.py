"""Measure puzzle-specific starting-value radices on a deterministic sample."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path(
    "artifacts/authorial-synthesis-radices-256-before-start-bases.csv"
)
SAMPLE_SIZE = 20
HARD_COUNT = 10
WORKERS = 4


def read_submission(path: Path):
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Synthesize and replay one candidate with puzzle-specific radix bases."""
    puzzle, incumbent_length = job
    seed_limit = min(8, puzzle.value_limit, max(0, puzzle.registers - len(puzzle.starting_values) - 2))
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
        include_starting_value_radices=True,
    ).solve(
        puzzle,
        target_order=_easy_first_target_order(puzzle.targets),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
        dynamic_order=True,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, len(candidate), incumbent_length


def main():
    """Compare starting-value bases against the fixed base-256 incumbent."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(BASELINE_PATH)
    if set(incumbent) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    ranked = sorted(puzzles, key=lambda puzzle: len(incumbent[puzzle.puzzle_id]), reverse=True)
    hard = ranked[:HARD_COUNT]
    remainder = [puzzle for puzzle in puzzles if puzzle not in hard]
    sample = hard + random.Random(20261217).sample(remainder, SAMPLE_SIZE - HARD_COUNT)
    print(f"sample={len(sample)} hard={len(hard)}", flush=True)
    results = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [
            pool.submit(solve_one, (puzzle, len(incumbent[puzzle.puzzle_id])))
            for puzzle in sample
        ]
        for completed, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            print(f"completed={completed}/{len(sample)} {result}", flush=True)
    saved = sum(max(0, previous - candidate) for _, candidate, previous in results)
    wins = sum(candidate < previous for _, candidate, previous in results)
    regressions = sum(candidate > previous for _, candidate, previous in results)
    print(f"saved={saved} wins={wins} regressions={regressions}")


if __name__ == "__main__":
    main()
