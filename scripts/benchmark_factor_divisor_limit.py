"""Compare bounded exact-factor catalogs on a fixed authorial puzzle sample."""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import random

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"
BASELINE_PATH = ROOT / "artifacts" / "authorial-synthesis-native-beam-expanded-pilot.csv"
OUTPUT_DIRECTORY = ROOT / "artifacts"
SEED = 20261213
DIVISOR_LIMITS = (128, 512)


def read_submission(path: Path) -> dict[str, list]:
    """Read programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def select_sample(puzzles: list, baseline: dict[str, list], hard_count: int, random_count: int):
    """Select the costliest puzzles and a deterministic random remainder."""
    hard = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)[
        :hard_count
    ]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remainder = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(SEED).shuffle(remainder)
    return hard + remainder[:random_count]


def solve_one(job: tuple) -> tuple[int, str, list, int]:
    """Generate one exact-factor candidate and replay it before returning."""
    puzzle, divisor_limit = job
    seed_limit = min(8, puzzle.value_limit, max(0, puzzle.registers - len(puzzle.starting_values) - 2))
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
        factor_divisor_limit=divisor_limit,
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
    return divisor_limit, puzzle.puzzle_id, candidate, len(candidate)


def parse_args() -> argparse.Namespace:
    """Parse frozen sample and output settings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    parser.add_argument("--output-directory", type=Path, default=OUTPUT_DIRECTORY)
    parser.add_argument("--hard-count", type=int, default=4)
    parser.add_argument("--random-count", type=int, default=4)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.hard_count < 1 or args.random_count < 0 or args.workers < 1:
        parser.error("hard-count and workers must be positive; random-count cannot be negative")
    return args


def main() -> None:
    """Evaluate both divisor budgets against the same replay-validated baseline."""
    args = parse_args()
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, args.baseline)
    sample = select_sample(puzzles, baseline, args.hard_count, args.random_count)
    selected = {limit: dict(baseline) for limit in DIVISOR_LIMITS}
    jobs = [(puzzle, limit) for limit in DIVISOR_LIMITS for puzzle in sample]

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), start=1):
            divisor_limit, puzzle_id, candidate, candidate_length = future.result()
            incumbent_length = len(baseline[puzzle_id])
            if candidate_length < incumbent_length:
                selected[divisor_limit][puzzle_id] = candidate
            print(
                f"completed={completed}/{len(jobs)} limit={divisor_limit} "
                f"puzzle={puzzle_id} candidate={candidate_length} "
                f"baseline={incumbent_length}",
                flush=True,
            )

    for divisor_limit in DIVISOR_LIMITS:
        output_path = args.output_directory / f"authorial-factor-divisors-{divisor_limit}-pilot.csv"
        write_submission(
            output_path,
            [(puzzle.puzzle_id, selected[divisor_limit][puzzle.puzzle_id]) for puzzle in puzzles],
        )
        _, score = validate_submission(puzzles, output_path)
        wins = sum(
            len(selected[divisor_limit][puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id])
            for puzzle in sample
        )
        print(
            f"DIVISOR_LIMIT={divisor_limit} baseline={sum(map(len, baseline.values()))} "
            f"candidate={score} wins={wins} sample={len(sample)} output={output_path}",
            flush=True,
        )


if __name__ == "__main__":
    main()
