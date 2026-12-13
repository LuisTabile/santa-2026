"""Search unobserved one-step target recipes and retain strict local gains."""

import csv
import hashlib
import json
from pathlib import Path

from santa_elf.optimizer import ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission

PUZZLES_PATH = Path("data/puzzles.csv")
SOURCE_PATH = Path(
    "artifacts/authorial-synthesis-expression-factor-offsets.snapshot.csv"
)
INCUMBENT_PATH = Path("artifacts/authorial-synthesis-value-dag-compacted.csv")
OUTPUT_PATH = Path("artifacts/authorial-synthesis-target-recipe-rewrites.csv")
PARTIAL_PATH = Path("artifacts/authorial-synthesis-target-recipe-rewrites.partial.csv")
STATE_PATH = Path("artifacts/authorial-synthesis-target-recipe-rewrites.checkpoint.json")
CHECKPOINT_INTERVAL = 25


def read_submission(path: Path) -> dict[str, list]:
    """Load programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def file_digest(path: Path) -> str:
    """Return the SHA-256 digest of an input candidate."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_checkpoint(
    puzzles: list,
    selected: dict[str, list],
    completed: set[str],
    source_hash: str,
) -> None:
    """Persist a complete valid candidate and its resumable progress state."""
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
    """Rewrite target producers, checkpoint progress, and validate the final CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    source_hash = file_digest(SOURCE_PATH)
    source = read_submission(SOURCE_PATH)
    incumbent = read_submission(INCUMBENT_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(source) != puzzle_ids or set(incumbent) != puzzle_ids:
        raise ValueError("Source and incumbent IDs must match the scored puzzle set")
    validate_submission(puzzles, SOURCE_PATH)
    validate_submission(puzzles, INCUMBENT_PATH)

    selected = {
        puzzle.puzzle_id: min(
            (source[puzzle.puzzle_id], incumbent[puzzle.puzzle_id]), key=len
        )
        for puzzle in puzzles
    }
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
    for puzzle in puzzles:
        puzzle_id = puzzle.puzzle_id
        if puzzle_id in completed:
            continue
        candidate = ValueDagCompactor.optimize(puzzle, source[puzzle_id])
        simulate(puzzle, candidate)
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
    print(f"TARGET_RECIPE_REWRITE_SCORE={score}", flush=True)


if __name__ == "__main__":
    main()
