"""Benchmark greedy dynamic target scheduling on a deterministic puzzle sample."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-future-retention.csv")
SAMPLE_SIZE = 100
HARD_COUNT = 50
SEED_LIMIT = 40


def read_programs(path: Path):
    """Load submission programs indexed by puzzle ID."""
    with path.open("r", encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Run the dynamic strategy and validate its full target coverage."""
    puzzle, baseline_length = job
    seed_limit = min(
        SEED_LIMIT,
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
    return puzzle.puzzle_id, len(candidate), baseline_length


def main():
    """Compare greedy scheduling with the full-set incumbent on a fixed sample."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_programs(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    ranked = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)
    hard = ranked[:HARD_COUNT]
    remaining = [puzzle for puzzle in puzzles if puzzle not in hard]
    sample = hard + random.Random(2026).sample(remaining, SAMPLE_SIZE - len(hard))
    jobs = ((puzzle, len(baseline[puzzle.puzzle_id])) for puzzle in sample)
    print(f"sample={len(sample)} hard={len(hard)}", flush=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(solve_one, jobs, chunksize=1))

    baseline_score = sum(previous for _, _, previous in results)
    candidate_score = sum(min(candidate, previous) for _, candidate, previous in results)
    wins = sum(candidate < previous for _, candidate, previous in results)
    print(
        f"dynamic_order baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins}",
        flush=True,
    )


if __name__ == "__main__":
    main()
