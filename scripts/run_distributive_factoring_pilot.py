"""Evaluate bounded distributive rewrites on a cost-ranked scored sample."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import time

from santa_elf.models import Instruction, Puzzle
from santa_elf.optimizer import ValueDagCompactor
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE = ROOT / "artifacts" / "authorial-live-range-scheduler-229043.csv"
DEFAULT_OUTPUT = ROOT / "artifacts" / "authorial-distributive-factoring-opportunity-sweep.csv"


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Load a candidate CSV into a puzzle-indexed program mapping."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {
            row["id"]: load_program(row["program"])
            for row in csv.DictReader(stream)
        }


def select_sample(
    puzzles: list[Puzzle],
    baseline: dict[str, list[Instruction]],
    *,
    limit: int,
    include_ids: list[str] | None = None,
) -> list[Puzzle]:
    """Select explicit puzzle IDs in dataset order or rank by program cost."""
    requested_ids = set(include_ids or ())
    known_ids = {puzzle.puzzle_id for puzzle in puzzles}
    missing_ids = sorted(requested_ids - known_ids)
    if missing_ids:
        raise ValueError(f"Unknown puzzle IDs: {missing_ids}")
    if requested_ids:
        return [puzzle for puzzle in puzzles if puzzle.puzzle_id in requested_ids]
    return sorted(
        puzzles,
        key=lambda puzzle: (-len(baseline[puzzle.puzzle_id]), puzzle.puzzle_id),
    )[:limit]


def run_pilot(args: argparse.Namespace) -> None:
    """Try factoring rewrites on the most expensive incumbent programs."""
    puzzles = load_puzzles(args.puzzles)
    baseline = read_submission(args.baseline)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    _, baseline_score = validate_submission(puzzles, args.baseline)
    sample = select_sample(
        puzzles,
        baseline,
        limit=args.limit,
        include_ids=args.include_id,
    )
    selected = dict(baseline)
    started = time.perf_counter()
    for index, puzzle in enumerate(sample, start=1):
        incumbent = baseline[puzzle.puzzle_id]
        candidate = ValueDagCompactor.optimize_candidates(
            puzzle,
            (incumbent,),
            search_distributive_factoring=True,
            distributive_factor_limit=args.factor_limit,
            distributive_helper_limit=args.helper_limit,
            distributive_pair_limit=args.pair_limit,
            producer_search_limit=args.producer_search_limit,
        )
        if len(candidate) < len(incumbent):
            selected[puzzle.puzzle_id] = candidate
        print(
            f"{index}/{len(sample)} {puzzle.puzzle_id} "
            f"baseline={len(incumbent)} selected={len(selected[puzzle.puzzle_id])}",
            flush=True,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_submission(
        args.output,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, candidate_score = validate_submission(puzzles, args.output)
    wins = sum(
        len(selected[puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id])
        for puzzle in sample
    )
    print(
        f"DISTRIBUTIVE_FACTORING baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins} sample={len(sample)} "
        f"factor_limit={args.factor_limit} helper_limit={args.helper_limit} "
        f"pair_limit={args.pair_limit} seconds={time.perf_counter() - started:.2f} "
        f"output={args.output}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse paths and strict work limits for the scored pilot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", type=Path, default=ROOT / "data" / "puzzles.csv")
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument(
        "--include-id",
        action="append",
        default=[],
        help="Select a puzzle explicitly; repeat to include multiple IDs",
    )
    parser.add_argument("--factor-limit", type=int, default=64)
    parser.add_argument("--helper-limit", type=int, default=32)
    parser.add_argument("--pair-limit", type=int, default=10_000)
    parser.add_argument("--producer-search-limit", type=int, default=8)
    args = parser.parse_args()
    if min(
        args.limit,
        args.factor_limit,
        args.helper_limit,
        args.pair_limit,
        args.producer_search_limit,
    ) < 1:
        parser.error("Pilot and rewrite limits must be positive")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
