"""Measure reusable expression closures from the persistent register basis."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-best-producer-cones.csv")
SAMPLE_SIZE = 8
HARD_COUNT = 4
WORKERS = 4
DEPTHS = (1, 2, 3)


class PersistentClosureSolver(BinaryConstructionSolver):
    """Expose deeper expressions built only from values retained across targets."""

    def __init__(self, stable_depth, **kwargs):
        super().__init__(**kwargs)
        self._stable_depth = stable_depth
        self._stable_expressions = {}

    def _seed_shared_target_factors(self, targets, limit):
        super()._seed_shared_target_factors(targets, limit)
        stable_values = {
            value for value in self._registers
            if value is not None and value in self._persistent_values
        }
        self._stable_expressions = self._build_value_expressions(
            stable_values,
            max_cost=self._stable_depth,
        )

    def _shallow_expression_pool(self):
        expressions = super()._shallow_expression_pool()
        for value, expression in self._stable_expressions.items():
            current = expressions.get(value)
            if current is None or expression.cost < current.cost:
                expressions[value] = expression
        return expressions


def read_submission(path):
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Generate a candidate using one persistent-basis closure depth."""
    puzzle, depth, incumbent_length = job
    limit = min(8, puzzle.value_limit, max(0, puzzle.registers - len(puzzle.starting_values) - 2))
    candidate = PersistentClosureSolver(
        depth,
        reverse_depth=2,
        reverse_beam_width=16,
        preserve_future_values=True,
    ).solve(
        puzzle,
        target_order=_easy_first_target_order(puzzle.targets),
        use_shallow=True,
        seed_limit=limit,
        shared_factor_limit=2,
        dynamic_order=True,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, depth, len(candidate), incumbent_length


def main():
    """Compare deeper reusable expression dictionaries on a deterministic sample."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(BASELINE_PATH)
    ranked = sorted(puzzles, key=lambda puzzle: len(incumbent[puzzle.puzzle_id]), reverse=True)
    hard = ranked[:HARD_COUNT]
    remaining = [puzzle for puzzle in puzzles if puzzle not in hard]
    sample = hard + random.Random(20261216).sample(remaining, SAMPLE_SIZE - len(hard))
    baseline_score = sum(len(incumbent[puzzle.puzzle_id]) for puzzle in sample)
    print(f"sample={len(sample)} baseline={baseline_score}", flush=True)
    jobs = [(puzzle, depth, len(incumbent[puzzle.puzzle_id]))
            for depth in DEPTHS for puzzle in sample]
    results = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            print(f"completed={index}/{len(jobs)} {result}", flush=True)
    for depth in DEPTHS:
        rows = [row for row in results if row[1] == depth]
        score = sum(min(candidate, prior) for _, _, candidate, prior in rows)
        wins = sum(candidate < prior for _, _, candidate, prior in rows)
        print(f"closure_depth={depth} score={score} saved={baseline_score-score} wins={wins}")


if __name__ == "__main__":
    main()
