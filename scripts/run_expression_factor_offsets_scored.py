"""Synthesize a complete scored candidate with expression-factor offsets."""

import csv
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-reverse-anchor-sample.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-expression-factor-offsets.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-expression-factor-offsets.partial.csv")
TEMP_PATH = Path("artifacts/authorial-synthesis-expression-factor-offsets.partial.tmp.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-expression-factor-offsets.checkpoint.json")
TEMP_STATE_PATH = Path("artifacts/authorial-synthesis-expression-factor-offsets.checkpoint.tmp.json")
WORKERS = 16
SEED_LIMIT = 8
CONFIGURATION = "hard-target-reverse-anchor-baseline-expression-factor-offsets-v1"


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, list, int]:
    """Synthesize and replay one scored candidate with expression offsets."""
    puzzle = job[0]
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
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate, len(candidate)


def main() -> None:
    """Retain per-puzzle improvements and checkpoint every validated result."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    baseline_hash = hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest()
    best_by_id = dict(baseline)
    completed_ids: set[str] = set()
    if PARTIAL_PATH.exists() and STATE_PATH.exists():
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if state.get("configuration") != CONFIGURATION:
            raise ValueError("Checkpoint was created with a different solver configuration")
        if state.get("baseline_sha256") != baseline_hash:
            raise ValueError("Checkpoint baseline does not match the current baseline")
        partial = read_submission(PARTIAL_PATH)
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
        """Atomically persist the selected programs and matching run state."""
        write_submission(
            TEMP_PATH,
            [(puzzle.puzzle_id, best_by_id[puzzle.puzzle_id]) for puzzle in puzzles],
        )
        os.replace(TEMP_PATH, PARTIAL_PATH)
        TEMP_STATE_PATH.write_text(
            json.dumps(
                {
                    "baseline_sha256": baseline_hash,
                    "completed_puzzle_ids": sorted(completed_ids),
                    "configuration": CONFIGURATION,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        os.replace(TEMP_STATE_PATH, STATE_PATH)

    write_checkpoint()
    jobs = [
        (puzzle,)
        for puzzle in puzzles
        if puzzle.puzzle_id not in completed_ids
    ]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for future in as_completed(futures):
            puzzle_id, candidate, candidate_length = future.result()
            prior_length = len(best_by_id[puzzle_id])
            if candidate_length < prior_length:
                best_by_id[puzzle_id] = candidate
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
    for puzzle in puzzles:
        simulate(puzzle, best_by_id[puzzle.puzzle_id])
    print(
        "FULL_SCORED_EXPRESSION_FACTOR_OFFSETS_SCORE="
        f"{sum(map(len, best_by_id.values()))}",
        flush=True,
    )


if __name__ == "__main__":
    main()
