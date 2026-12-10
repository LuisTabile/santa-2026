"""Puzzle CSV loading, canonical submission writing, and full validation."""

from __future__ import annotations

import csv
from contextlib import contextmanager
import json
from pathlib import Path
from typing import Iterable

from .models import Instruction, MAX_PROGRAM_BYTES, Puzzle, PuzzleError
from .simulator import ProgramError, SimulationResult, simulate


PUZZLE_COLUMNS = ("id", "starting_values", "targets", "value_limit", "registers")
SUBMISSION_COLUMNS = ("id", "program")


@contextmanager
def _expanded_csv_field_limit():
    """Temporarily allow reading cells large enough to report byte-limit errors."""
    previous_limit = csv.field_size_limit()
    csv.field_size_limit(max(previous_limit, MAX_PROGRAM_BYTES * 16))
    try:
        yield
    finally:
        csv.field_size_limit(previous_limit)


def load_puzzles(path: str | Path) -> list[Puzzle]:
    """Load and validate puzzles from a competition-format CSV file."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not set(PUZZLE_COLUMNS).issubset(reader.fieldnames):
            raise PuzzleError(f"Puzzle CSV must include columns: {', '.join(PUZZLE_COLUMNS)}")
        puzzles = [Puzzle.from_csv_row(row) for row in reader]
    if not puzzles:
        raise PuzzleError("Puzzle CSV contains no rows")
    ids = [puzzle.puzzle_id for puzzle in puzzles]
    if len(ids) != len(set(ids)):
        raise PuzzleError("Puzzle IDs must be unique")
    return puzzles


def load_program(value: str) -> list[Instruction]:
    """Parse a program cell containing a JSON array of instructions."""
    try:
        raw = json.loads(value)
    except json.JSONDecodeError as error:
        raise PuzzleError(f"Program cell is not valid JSON: {error}") from error
    if not isinstance(raw, list):
        raise PuzzleError("Program cell must contain a JSON array")
    return [Instruction.from_json_value(item) for item in raw]


def write_submission(path: str | Path, rows: Iterable[tuple[str, list[Instruction]]]) -> None:
    """Write canonical UTF-8 CSV with exactly the required submission columns."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(SUBMISSION_COLUMNS)
        for puzzle_id, program in rows:
            cell = json.dumps([instruction.as_list() for instruction in program], separators=(",", ":"))
            if len(cell.encode("utf-8")) > MAX_PROGRAM_BYTES:
                raise PuzzleError(f"Program cell for {puzzle_id} exceeds the Kaggle byte limit")
            writer.writerow((puzzle_id, cell))


def validate_submission(
    puzzles: Iterable[Puzzle], submission_path: str | Path
) -> tuple[dict[str, SimulationResult], int]:
    """Validate schema, puzzle identities, limits, and execution for every row."""
    puzzle_list = list(puzzles)
    by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzle_list}
    results: dict[str, SimulationResult] = {}
    score = 0

    try:
        with _expanded_csv_field_limit():
            with Path(submission_path).open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != list(SUBMISSION_COLUMNS):
                    raise PuzzleError("Submission columns must be exactly 'id,program' in that order")
                seen: set[str] = set()
                for row in reader:
                    puzzle_id = row["id"]
                    if puzzle_id not in by_id:
                        raise PuzzleError(f"Unexpected puzzle ID: {puzzle_id}")
                    if puzzle_id in seen:
                        raise PuzzleError(f"Duplicate puzzle ID: {puzzle_id}")
                    seen.add(puzzle_id)
                    cell = row["program"]
                    if len(cell.encode("utf-8")) > MAX_PROGRAM_BYTES:
                        raise PuzzleError(f"Program cell for {puzzle_id} exceeds the Kaggle byte limit")
                    program = load_program(cell)
                    result = simulate(by_id[puzzle_id], program)
                    results[puzzle_id] = result
                    score += len(program)
    except csv.Error as error:
        raise PuzzleError(f"Invalid submission CSV: {error}") from error

    missing_ids = set(by_id).difference(results)
    if missing_ids:
        raise PuzzleError(f"Submission is missing {len(missing_ids)} puzzle IDs")
    return results, score


def merge_candidate_portfolios(
    puzzles: Iterable[Puzzle],
    portfolio_paths: Iterable[str | Path],
    output_path: str | Path,
    baseline_path: str | Path | None = None,
) -> tuple[int, int]:
    """Select the shortest replay-valid program per puzzle from public portfolios.

    Portfolio CSVs must contain ``id`` and ``program`` columns. Invalid candidate
    rows are ignored; every selected candidate is replayed against the local puzzle.
    If a baseline is provided, its validated program is included in the competition.
    Returns the merged instruction score and number of selected external programs.
    """
    puzzle_list = list(puzzles)
    by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzle_list}
    selected: dict[str, list[Instruction]] = {}
    if baseline_path is not None:
        with _expanded_csv_field_limit():
            with Path(baseline_path).open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != list(SUBMISSION_COLUMNS):
                    raise PuzzleError("Baseline columns must be exactly 'id,program'")
                for row in reader:
                    puzzle_id = row["id"]
                    if puzzle_id not in by_id or puzzle_id in selected:
                        raise PuzzleError(f"Unexpected or duplicate baseline puzzle ID: {puzzle_id}")
                    program = load_program(row["program"])
                    simulate(by_id[puzzle_id], program)
                    selected[puzzle_id] = program

    external_ids: set[str] = set()
    for portfolio_path in portfolio_paths:
        with _expanded_csv_field_limit():
            with Path(portfolio_path).open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames is None or not {"id", "program"}.issubset(reader.fieldnames):
                    raise PuzzleError(f"Portfolio {portfolio_path} must include id and program columns")
                for row in reader:
                    puzzle_id = row["id"]
                    puzzle = by_id.get(puzzle_id)
                    if puzzle is None:
                        continue
                    try:
                        candidate = load_program(row["program"])
                        simulate(puzzle, candidate)
                    except (PuzzleError, ProgramError):
                        continue
                    current = selected.get(puzzle_id)
                    if current is None or len(candidate) < len(current):
                        selected[puzzle_id] = candidate
                        external_ids.add(puzzle_id)

    missing_ids = set(by_id).difference(selected)
    if missing_ids:
        raise PuzzleError(f"No valid program found for {len(missing_ids)} puzzles")
    write_submission(
        output_path,
        ((puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzle_list),
    )
    score = sum(len(program) for program in selected.values())
    return score, len(external_ids)

