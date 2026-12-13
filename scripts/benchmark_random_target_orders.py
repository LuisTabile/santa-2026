"""Compare seeded target-order restarts on the hardest local puzzles."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-value-dag-compacted.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-random-order-pilot.csv")
SAMPLE_SIZE = 4
ORDER_SEEDS = (1_701, 2_909)
WORKERS = 2
SEED_LIMIT = 8


def read_submission(path: Path) -> dict[str, list]:
    """Load candidate programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, int, int]:
    """Build and validate one candidate under a deterministic target permutation."""
    puzzle, order_seed = job
    random_seed = order_seed + sum(puzzle.puzzle_id.encode("ascii"))
    target_order = list(puzzle.targets)
    random.Random(random_seed).shuffle(target_order)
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
        preserve_future_values=True,
        include_starting_value_radices=True,
    ).solve(
        puzzle,
        target_order=tuple(target_order),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    candidate = ValueDagCompactor.optimize(puzzle, candidate)
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, order_seed, candidate


def main() -> None:
    """Test two seeded restarts on the four longest local programs."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if set(baseline) != set(puzzle_by_id):
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    for puzzle in puzzles:
        simulate(puzzle, baseline[puzzle.puzzle_id])

    sample_ids = sorted(
        baseline,
        key=lambda puzzle_id: (-len(baseline[puzzle_id]), puzzle_id),
    )[:SAMPLE_SIZE]
    best_by_id = dict(baseline)
    jobs = [
        (puzzle_by_id[puzzle_id], seed)
        for puzzle_id in sample_ids
        for seed in ORDER_SEEDS
    ]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), 1):
            puzzle_id, seed, candidate = future.result()
            if len(candidate) < len(best_by_id[puzzle_id]):
                best_by_id[puzzle_id] = candidate
            write_submission(
                OUTPUT_PATH,
                [(puzzle.puzzle_id, best_by_id[puzzle.puzzle_id]) for puzzle in puzzles],
            )
            print(
                f"{completed}/{len(jobs)} {puzzle_id} seed={seed} "
                f"candidate={len(candidate)} selected={len(best_by_id[puzzle_id])} "
                f"baseline={len(baseline[puzzle_id])}",
                flush=True,
            )

    selected_score = sum(map(len, best_by_id.values()))
    print(
        f"RANDOM_ORDER_PILOT_SCORE={selected_score} "
        f"saved={sum(map(len, baseline.values())) - selected_score}",
        flush=True,
    )


if __name__ == "__main__":
    main()
