"""Measure expression-derived target factors on the hardest scored puzzles."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-persistent-closure.csv")
SAMPLE_SIZE = 20
WORKERS = 8


def read_submission(path):
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Generate a target factor candidate from start and persistent expressions."""
    puzzle, incumbent_length = job
    seed_limit = min(8, puzzle.value_limit, max(0, puzzle.registers - len(puzzle.starting_values) - 2))
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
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
    """Compare the factor-search variant against the complete authorial incumbent."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(BASELINE_PATH)
    sample = random.Random(20261218).sample(puzzles, SAMPLE_SIZE)
    baseline_score = sum(len(incumbent[puzzle.puzzle_id]) for puzzle in sample)
    print(f"sample={len(sample)} baseline={baseline_score}", flush=True)
    jobs = [(puzzle, len(incumbent[puzzle.puzzle_id])) for puzzle in sample]
    results = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            print(f"completed={index}/{len(jobs)} {result}", flush=True)
    score = sum(min(candidate, prior) for _, candidate, prior in results)
    wins = sum(candidate < prior for _, candidate, prior in results)
    saved = sum(max(0, prior - candidate) for _, candidate, prior in results)
    print(f"score={score} saved={saved} wins={wins}")


if __name__ == "__main__":
    main()
