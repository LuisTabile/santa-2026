"""Search bounded two-operation target recipes over a validated authorial DAG."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path

from santa_elf.optimizer import ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
SOURCE_PATH = Path("artifacts/authorial-synthesis-target-recipe-rewrites.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-two-step-recipes.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-two-step-recipes.partial.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-two-step-recipes.checkpoint.json")
WORKERS = 2
CHECKPOINT_INTERVAL = 25


def read_submission(path: Path) -> dict[str, list]:
    """Load programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def file_digest(path: Path) -> str:
    """Return the SHA-256 digest of the frozen source candidate."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def solve_one(job: tuple) -> tuple[str, list]:
    """Build and replay a candidate using up to two new arithmetic steps."""
    puzzle, source_program = job
    candidate = ValueDagCompactor.optimize(
        puzzle,
        source_program,
        search_two_step_target_recipes=True,
    )
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate


def write_checkpoint(
    puzzles: list,
    selected: dict[str, list],
    completed: set[str],
    source_hash: str,
) -> None:
    """Atomically persist a complete candidate and its resume metadata."""
    temporary_output = PARTIAL_PATH.with_suffix(".tmp.csv")
    write_submission(
        temporary_output,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    temporary_state = STATE_PATH.with_suffix(".tmp")
    temporary_state.write_text(
        json.dumps(
            {
                "source_sha256": source_hash,
                "completed_puzzle_ids": sorted(completed),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    temporary_output.replace(PARTIAL_PATH)
    temporary_state.replace(STATE_PATH)


def main() -> None:
    """Run two-step rewrites, checkpoint every batch, and validate the final CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    source_hash = file_digest(SOURCE_PATH)
    source = read_submission(SOURCE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(source) != puzzle_ids:
        raise ValueError("Source IDs do not match the scored puzzle set")
    validate_submission(puzzles, SOURCE_PATH)

    selected = dict(source)
    completed: set[str] = set()
    if PARTIAL_PATH.exists() != STATE_PATH.exists():
        raise ValueError("Partial output and checkpoint metadata must exist together")
    if PARTIAL_PATH.exists():
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if state.get("source_sha256") != source_hash:
            raise ValueError("Checkpoint source hash does not match the frozen input")
        saved = read_submission(PARTIAL_PATH)
        if set(saved) != puzzle_ids:
            raise ValueError("Checkpoint IDs do not match the scored puzzle set")
        for puzzle in puzzles:
            candidate = saved[puzzle.puzzle_id]
            simulate(puzzle, candidate)
            if len(candidate) < len(selected[puzzle.puzzle_id]):
                selected[puzzle.puzzle_id] = candidate
        completed = set(state["completed_puzzle_ids"])
        if not completed.issubset(puzzle_ids):
            raise ValueError("Checkpoint contains unknown puzzle IDs")

    source_score = sum(len(program) for program in source.values())
    jobs = (
        (puzzle, source[puzzle.puzzle_id])
        for puzzle in puzzles
        if puzzle.puzzle_id not in completed
    )
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(solve_one, job): job[0].puzzle_id for job in jobs}
        for future in as_completed(futures):
            puzzle_id, candidate = future.result()
            if len(candidate) < len(selected[puzzle_id]):
                selected[puzzle_id] = candidate
            completed.add(puzzle_id)
            if len(completed) % CHECKPOINT_INTERVAL == 0 or len(completed) == len(puzzles):
                write_checkpoint(puzzles, selected, completed, source_hash)
                score = sum(len(selected[item.puzzle_id]) for item in puzzles)
                print(
                    f"completed={len(completed)}/{len(puzzles)} score={score} "
                    f"saved={source_score - score}",
                    flush=True,
                )

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, score = validate_submission(puzzles, OUTPUT_PATH)
    print(f"TWO_STEP_TARGET_RECIPE_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
