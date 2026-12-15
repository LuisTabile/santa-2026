"""Run a bounded authorial pilot for shared target-difference recipes."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random
import time

from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission
from santa_elf.target_structure import (
    discover_scaled_difference_routes,
    synthesize_scaled_difference_candidate,
)


ROOT = Path(__file__).resolve().parents[1]


def read_submission(path: Path) -> dict[str, list]:
    """Load programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def select_sample(puzzles, baseline, *, hard_count: int, random_count: int, seed: int):
    """Select the highest-cost puzzles and a deterministic random remainder."""
    hard = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)[
        :hard_count
    ]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remainder = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(seed).shuffle(remainder)
    return hard + remainder[:random_count]


def run_pilot(args: argparse.Namespace) -> None:
    """Generate target-derived routes, retain strict gains, and validate output."""
    puzzle_path = args.puzzles or ROOT / "data" / "puzzles.csv"
    baseline_path = args.baseline
    output_path = args.output
    puzzles = load_puzzles(puzzle_path)
    baseline = read_submission(baseline_path)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Authorial baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, baseline_path)

    sample = select_sample(
        puzzles,
        baseline,
        hard_count=args.hard_count,
        random_count=args.random_count,
        seed=args.seed,
    )
    selected = dict(baseline)
    started = time.perf_counter()
    total_routes = 0
    wins = 0
    saved = 0
    for puzzle in sample:
        routes = discover_scaled_difference_routes(
            puzzle,
            residual_limit=args.residual_limit,
            scale_limit=args.scale_limit,
            routes_per_target=args.routes_per_target,
        )
        candidate = synthesize_scaled_difference_candidate(
            puzzle,
            baseline[puzzle.puzzle_id],
            routes,
        )
        simulate(puzzle, candidate)
        total_routes += len(routes)
        delta = len(baseline[puzzle.puzzle_id]) - len(candidate)
        if delta > 0:
            selected[puzzle.puzzle_id] = candidate
            wins += 1
            saved += delta
        print(
            f"{puzzle.puzzle_id}: routes={len(routes)} "
            f"baseline={len(baseline[puzzle.puzzle_id])} candidate={len(candidate)}",
            flush=True,
        )

    write_submission(
        output_path,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, baseline_score = validate_submission(puzzles, baseline_path)
    _, candidate_score = validate_submission(puzzles, output_path)
    print(
        f"PILOT baseline={baseline_score} candidate={candidate_score} "
        f"delta={candidate_score - baseline_score} saved={saved} wins={wins} "
        f"routes={total_routes} sample={len(sample)} seconds={time.perf_counter() - started:.2f}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse bounded pilot paths and route-search limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", type=Path, help="Scored puzzle CSV")
    parser.add_argument("--baseline", type=Path, required=True, help="Validated authorial CSV")
    parser.add_argument("--output", type=Path, required=True, help="Full candidate CSV output")
    parser.add_argument("--hard-count", type=int, default=1)
    parser.add_argument("--random-count", type=int, default=7)
    parser.add_argument("--seed", type=int, default=20261273)
    parser.add_argument("--residual-limit", type=int, default=16)
    parser.add_argument("--scale-limit", type=int, default=1024)
    parser.add_argument("--routes-per-target", type=int, default=2)
    args = parser.parse_args()
    if args.hard_count < 1 or args.random_count < 0:
        parser.error("hard-count must be positive and random-count must be nonnegative")
    if args.residual_limit < 0 or args.scale_limit < 1 or args.routes_per_target < 1:
        parser.error("route limits must be positive, except residual-limit may be zero")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
