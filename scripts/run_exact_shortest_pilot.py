"""Compare bounded exact shortest-program search with a frozen authorial incumbent."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from santa_elf.exact_search import exact_shortest_program
from santa_elf.models import Instruction
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission


ROOT = Path(__file__).resolve().parents[1]


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Read an incumbent CSV indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def run_pilot(args: argparse.Namespace) -> None:
    """Search the shortest bounded sample and retain only proven improvements."""
    puzzles = load_puzzles(args.puzzles)
    baseline = read_submission(args.baseline)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, args.baseline)
    eligible = [
        puzzle for puzzle in puzzles
        if len(puzzle.targets) <= args.max_targets
        and len(baseline[puzzle.puzzle_id]) <= args.max_incumbent
    ]
    sample = sorted(
        eligible,
        key=lambda puzzle: (len(baseline[puzzle.puzzle_id]), puzzle.puzzle_id),
    )[: args.limit]
    selected = dict(baseline)
    for puzzle in sample:
        result = exact_shortest_program(
            puzzle,
            max_steps=args.max_steps,
            max_states=args.max_states,
        )
        if result.program is not None and len(result.program) < len(selected[puzzle.puzzle_id]):
            selected[puzzle.puzzle_id] = list(result.program)
        print(
            f"{puzzle.puzzle_id}: incumbent={len(baseline[puzzle.puzzle_id])} "
            f"exact={None if result.program is None else len(result.program)} "
            f"status={result.status} states={result.states_visited}",
            flush=True,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_submission(args.output, [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles])
    _, baseline_score = validate_submission(puzzles, args.baseline)
    _, candidate_score = validate_submission(puzzles, args.output)
    print(
        f"EXACT_SHORTEST baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score-candidate_score} sample={len(sample)} eligible={len(eligible)} "
        f"max_targets={args.max_targets} max_states={args.max_states} max_steps={args.max_steps}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse frozen sample and exact-search limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", type=Path, default=ROOT / "data" / "puzzles.csv")
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=16)
    parser.add_argument("--max-targets", type=int, default=3)
    parser.add_argument("--max-incumbent", type=int, default=40)
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--max-states", type=int, default=20_000)
    args = parser.parse_args()
    if min(args.limit, args.max_targets, args.max_incumbent, args.max_states) < 1 or args.max_steps < 0:
        parser.error("sample and search bounds are invalid")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
