"""Run a checkpointed authorial search with a greedy dynamic target schedule."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-future-retention.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-dynamic-order.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-dynamic-order.partial.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-dynamic-order.checkpoint.json")
WORKERS = 10
SEED_LIMIT = 40


def read_submission(path: Path):
    """Load submission programs indexed by puzzle ID."""
    with path.open("r", encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Solve one puzzle and retain the shorter simulator-verified program."""
    index, puzzle, baseline = job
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
    winner = candidate if len(candidate) < len(baseline) else baseline
    return index, puzzle.puzzle_id, winner, len(candidate), len(baseline)


def main():
    """Generate a resumable full scored-set candidate."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    best_by_id = dict(baseline)
    completed_ids = set()
    if PARTIAL_PATH.exists() and STATE_PATH.exists():
        partial = read_submission(PARTIAL_PATH)
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if set(partial) != puzzle_ids:
            raise ValueError("Partial checkpoint IDs do not match the scored puzzle set")
        for puzzle in puzzles:
            program = partial[puzzle.puzzle_id]
            simulate(puzzle, program)
            if len(program) < len(best_by_id[puzzle.puzzle_id]):
                best_by_id[puzzle.puzzle_id] = program
        completed_ids = set(state["completed_puzzle_ids"])
        if not completed_ids.issubset(puzzle_ids):
            raise ValueError("Checkpoint contains unknown puzzle IDs")

    def write_checkpoint():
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
        (index, puzzle, best_by_id[puzzle.puzzle_id])
        for index, puzzle in enumerate(puzzles, 1)
        if puzzle.puzzle_id not in completed_ids
    )
    processed = 0
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for index, puzzle_id, program, candidate_length, prior_length in pool.map(
            solve_one, jobs, chunksize=1
        ):
            best_by_id[puzzle_id] = program
            completed_ids.add(puzzle_id)
            processed += 1
            if processed % 25 == 0 or len(completed_ids) == len(puzzles):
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
    print(f"FULL_AUTHORIAL_DYNAMIC_ORDER_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
