"""Run a full authorial pass with hard targets scheduled first."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-radices-256.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-hard-target-schedule.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-hard-target-schedule.partial.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-hard-target-schedule.checkpoint.json")
WORKERS = 8
SEED_LIMIT = 8


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Synthesize one puzzle and retain the incumbent on non-improving results."""
    index, puzzle, baseline = job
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
    winner = candidate if len(candidate) < len(baseline) else baseline
    return index, puzzle.puzzle_id, winner, len(candidate), len(baseline)


def main() -> None:
    """Resume the authorial sweep, writing a validated checkpoint per puzzle."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    best_by_id = dict(baseline)
    completed_ids: set[str] = set()
    if PARTIAL_PATH.exists() and STATE_PATH.exists():
        partial = read_submission(PARTIAL_PATH)
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if set(partial) != puzzle_ids:
            raise ValueError("Partial checkpoint IDs do not match the scored puzzle set")
        for puzzle in puzzles:
            candidate = partial[puzzle.puzzle_id]
            simulate(puzzle, candidate)
            if len(candidate) < len(best_by_id[puzzle.puzzle_id]):
                best_by_id[puzzle.puzzle_id] = candidate
        completed_ids = set(state["completed_puzzle_ids"])
        if not completed_ids.issubset(puzzle_ids):
            raise ValueError("Checkpoint contains unknown puzzle IDs")

    def write_checkpoint() -> None:
        write_submission(
            PARTIAL_PATH,
            [(puzzle.puzzle_id, best_by_id[puzzle.puzzle_id]) for puzzle in puzzles],
        )
        STATE_PATH.write_text(
            json.dumps({"completed_puzzle_ids": sorted(completed_ids)}, indent=2) + "\n",
            encoding="utf-8",
        )

    write_checkpoint()
    jobs = (
        (index, puzzle, baseline[puzzle.puzzle_id])
        for index, puzzle in enumerate(puzzles, 1)
        if puzzle.puzzle_id not in completed_ids
    )
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for future in as_completed(futures):
            index, puzzle_id, winner, candidate_length, prior_length = future.result()
            best_by_id[puzzle_id] = winner
            completed_ids.add(puzzle_id)
            write_checkpoint()
            score = sum(len(best_by_id[puzzle.puzzle_id]) for puzzle in puzzles)
            print(
                f"{len(completed_ids)}/{len(puzzles)} score={score} "
                f"last={puzzle_id} candidate={candidate_length} prior={prior_length}",
                flush=True,
            )

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, best_by_id[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    score = sum(map(len, best_by_id.values()))
    print(f"FULL_AUTHORIAL_HARD_TARGET_SCHEDULE_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
