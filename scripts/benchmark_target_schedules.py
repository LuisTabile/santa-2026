"""Compare deterministic target schedules against the authorial incumbent."""

import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-radices-256.csv")
SAMPLE_START = 16
SAMPLE_SIZE = 16
WORKERS = 4
SEED_LIMIT = 8
SCHEDULES = ("hard", "descending", "shuffle-2")


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def target_order(puzzle, schedule: str) -> tuple[int, ...]:
    """Build a repeatable target order for one search pass."""
    targets = puzzle.targets
    if schedule == "easy":
        return _easy_first_target_order(targets)
    if schedule == "hard":
        return tuple(reversed(_easy_first_target_order(targets)))
    if schedule == "ascending":
        return tuple(sorted(targets))
    if schedule == "descending":
        return tuple(sorted(targets, reverse=True))
    seed = int(schedule.removeprefix("shuffle-"))
    shuffled = list(targets)
    random.Random(seed).shuffle(shuffled)
    return tuple(shuffled)


def solve_one(job):
    """Synthesize and replay a candidate with one static target schedule."""
    puzzle, schedule = job
    seed_limit = min(
        SEED_LIMIT,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
    ).solve(
        puzzle,
        target_order=target_order(puzzle, schedule),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, schedule, len(candidate)


def main() -> None:
    """Report per-schedule savings using only independently generated rows."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(BASELINE_PATH)
    if set(incumbent) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    ranked = sorted(puzzles, key=lambda puzzle: len(incumbent[puzzle.puzzle_id]), reverse=True)
    sample = ranked[SAMPLE_START : SAMPLE_START + SAMPLE_SIZE]
    baseline_score = sum(len(incumbent[puzzle.puzzle_id]) for puzzle in sample)
    print(f"sample={len(sample)} baseline={baseline_score}", flush=True)

    results = []
    jobs = [(puzzle, schedule) for schedule in SCHEDULES for puzzle in sample]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            print(f"completed={completed}/{len(jobs)} {result}", flush=True)

    for schedule in SCHEDULES:
        rows = [row for row in results if row[1] == schedule]
        score = sum(min(length, len(incumbent[puzzle_id])) for puzzle_id, _, length in rows)
        wins = sum(length < len(incumbent[puzzle_id]) for puzzle_id, _, length in rows)
        print(
            f"schedule={schedule} score={score} saved={baseline_score - score} wins={wins}",
            flush=True,
        )

    best_by_id = {
        puzzle.puzzle_id: min(
            [len(incumbent[puzzle.puzzle_id])]
            + [length for puzzle_id, _, length in results if puzzle_id == puzzle.puzzle_id]
        )
        for puzzle in sample
    }
    print(f"all_schedules_score={sum(best_by_id.values())} saved={baseline_score-sum(best_by_id.values())}")


if __name__ == "__main__":
    main()
