"""Measure recombination of two locally generated candidate value graphs."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import random
import time

from santa_elf.optimizer import ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"
BASELINE_PATH = ROOT / "artifacts" / "authorial-synthesis-native-beam-pilot.csv"
ALTERNATE_PATH = ROOT / "artifacts" / "authorial-synthesis-expanded-radices.csv"
OUTPUT_PATH = ROOT / "artifacts" / "authorial-synthesis-candidate-graph-union-pilot.csv"
SEED = 20261213


def read_submission(path: Path) -> dict[str, list]:
    """Load locally generated programs indexed by puzzle ID."""
    import csv

    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def select_sample(puzzles, baseline, *, hard_count: int, random_count: int):
    """Choose the costliest authorial puzzles and a seeded random remainder."""
    hard = sorted(
        puzzles,
        key=lambda puzzle: len(baseline[puzzle.puzzle_id]),
        reverse=True,
    )[:hard_count]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(SEED).shuffle(remaining)
    return hard + remaining[:random_count]


def optimize_one(job: tuple) -> tuple[str, list, int, int]:
    """Rebuild a puzzle from the union of its two local arithmetic DAGs."""
    puzzle, baseline_program, alternate_program, strategy, time_limit = job
    candidate = ValueDagCompactor.optimize_candidates(
        puzzle,
        (baseline_program, alternate_program),
        search_two_step_target_recipes=False,
        producer_strategy=strategy,
        milp_time_limit=time_limit,
    )
    result = simulate(puzzle, candidate)
    if result.covered_targets != frozenset(puzzle.targets):
        raise AssertionError(f"Graph union lost target coverage for {puzzle.puzzle_id}")
    return puzzle.puzzle_id, candidate, len(candidate), len(baseline_program)


def run_pilot(args: argparse.Namespace) -> None:
    """Run the fixed authorial graph-union ablation and validate its CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    alternate = read_submission(ALTERNATE_PATH)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids or set(alternate) != puzzle_ids:
        raise ValueError("Authorial candidate IDs do not match the scored puzzle set")
    validate_submission(puzzles, BASELINE_PATH)
    validate_submission(puzzles, ALTERNATE_PATH)

    sample = select_sample(
        puzzles,
        baseline,
        hard_count=args.hard_count,
        random_count=args.random_count,
    )
    selected = dict(baseline)
    start = time.perf_counter()
    jobs = [
        (
            puzzle,
            baseline[puzzle.puzzle_id],
            alternate[puzzle.puzzle_id],
            args.strategy,
            args.milp_time_limit,
        )
        for puzzle in sample
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(optimize_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), start=1):
            puzzle_id, candidate, candidate_size, baseline_size = future.result()
            if candidate_size < baseline_size:
                selected[puzzle_id] = candidate
            print(
                f"completed={completed}/{len(sample)} puzzle={puzzle_id} "
                f"baseline={baseline_size} candidate={candidate_size}",
                flush=True,
            )

    write_submission(
        OUTPUT_PATH,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, baseline_score = validate_submission(puzzles, BASELINE_PATH)
    _, candidate_score = validate_submission(puzzles, OUTPUT_PATH)
    print(
        f"AUTHORIAL_GRAPH_UNION baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} sample={len(sample)} "
        f"strategy={args.strategy} seconds={time.perf_counter() - start:.2f}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse deterministic sample and worker limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hard-count", type=int, default=10)
    parser.add_argument("--random-count", type=int, default=10)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--strategy", choices=("greedy", "milp"), default="greedy")
    parser.add_argument("--milp-time-limit", type=float, default=10.0)
    args = parser.parse_args()
    if (
        args.hard_count < 1
        or args.random_count < 0
        or args.workers < 1
        or args.milp_time_limit <= 0
    ):
        parser.error("hard-count and workers must be positive; random-count cannot be negative")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
