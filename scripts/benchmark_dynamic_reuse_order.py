"""Measure a reuse-aware dynamic target order on a fixed scored sample."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles


PUZZLES_PATH = Path("data/puzzles.csv")
INCUMBENT_PATH = Path("artifacts/authorial-synthesis-two-step-recipes.csv")
SAMPLE_SIZE = 4
HARD_COUNT = 2
WORKERS = 4
REUSE_WEIGHT = 1.0


def read_programs(path: Path) -> dict[str, list]:
    """Load incumbent programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_candidate(puzzle, reuse_weight: float) -> list:
    """Generate and replay a dynamic candidate using the requested lookahead."""
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        preserve_future_values=True,
    ).solve(
        puzzle,
        target_order=_easy_first_target_order(puzzle.targets),
        use_shallow=False,
        dynamic_order=True,
        dynamic_reuse_weight=reuse_weight,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate)
    candidate = ValueDagCompactor.optimize(
        puzzle,
        candidate,
        search_two_step_target_recipes=True,
    )
    simulate(puzzle, candidate)
    return candidate


def solve_one(job: tuple) -> tuple[str, int, int, int]:
    """Compare default and reuse-aware schedules for one puzzle."""
    puzzle, incumbent_length = job
    baseline = solve_candidate(puzzle, 0.0)
    candidate = solve_candidate(puzzle, REUSE_WEIGHT)
    return puzzle.puzzle_id, len(baseline), len(candidate), incumbent_length


def main() -> None:
    """Run a deterministic hard-plus-random ablation."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_programs(INCUMBENT_PATH)
    if set(incumbent) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Incumbent IDs do not match the scored puzzle set")

    ranked = sorted(puzzles, key=lambda puzzle: len(incumbent[puzzle.puzzle_id]), reverse=True)
    hard = ranked[:HARD_COUNT]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    sample = hard + random.Random(20261213).sample(
        remaining,
        SAMPLE_SIZE - HARD_COUNT,
    )
    jobs = [(puzzle, len(incumbent[puzzle.puzzle_id])) for puzzle in sample]
    print(f"sample={len(sample)} hard={len(hard)} weight={REUSE_WEIGHT}", flush=True)

    results = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            print(
                f"completed={len(results)}/{len(jobs)} puzzle={result[0]} "
                f"default={result[1]} reuse={result[2]} incumbent={result[3]}",
                flush=True,
            )

    results.sort()

    baseline_total = sum(result[1] for result in results)
    candidate_total = sum(result[2] for result in results)
    selected_total = sum(min(result[2], result[3]) for result in results)
    wins = sum(result[2] < result[1] for result in results)
    print(
        f"default={baseline_total} reuse={candidate_total} "
        f"delta={candidate_total - baseline_total} wins={wins} "
        f"best_of_incumbent={selected_total}",
        flush=True,
    )
    print("puzzle,default,reuse,incumbent")
    for result in results:
        print(",".join(map(str, result)))


if __name__ == "__main__":
    main()
