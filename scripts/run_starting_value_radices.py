"""Generate a checkpointed authorial candidate with starting-value radix candidates and a base-256 catalog."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-radices-256-before-start-bases-275.csv")
SEARCH_BASELINE_PATH = Path("artifacts/authorial-synthesis-radices-256-before-start-bases-275.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-starting-value-radices.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-starting-value-radices.partial.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-starting-value-radices.checkpoint.json")
WORKERS = 10
SEED_LIMIT = 8
PERSISTENT_EXPRESSION_COST = 2
EXPRESSION_FACTOR_SEARCH = True


def read_submission(path: Path):
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Generate, simplify, and replay one deeper-closure candidate."""
    index, puzzle, baseline = job
    seed_limit = min(
        SEED_LIMIT,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=PERSISTENT_EXPRESSION_COST,
        expression_factor_search=EXPRESSION_FACTOR_SEARCH,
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
    winner = candidate if len(candidate) < len(baseline) else baseline
    return index, puzzle.puzzle_id, winner, len(candidate), len(baseline)


def main():
    """Resume generation, retaining the incumbent whenever it is shorter."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    search_baseline = read_submission(SEARCH_BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids or set(search_baseline) != puzzle_ids:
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
        (index, puzzle, search_baseline[puzzle.puzzle_id])
        for index, puzzle in enumerate(puzzles, 1)
        if puzzle.puzzle_id not in completed_ids
    )
    processed = 0
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for index, puzzle_id, program, candidate_length, prior_length in pool.map(
            solve_one, jobs, chunksize=1
        ):
            if len(program) < len(best_by_id[puzzle_id]):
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
    print(f"FULL_AUTHORIAL_STARTING_VALUE_RADICES_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()

