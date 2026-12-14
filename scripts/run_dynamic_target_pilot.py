"""Evaluate the authorial dynamic target schedule on a reproducible sample."""

from __future__ import annotations

import argparse
import csv
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Sequence

from santa_elf.models import Instruction, Puzzle
from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Load candidate programs indexed by puzzle ID."""
    with path.open("r", encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def select_sample(
    puzzles: Sequence[Puzzle],
    baseline: dict[str, list[Instruction]],
    *,
    seed: int,
    hard_count: int,
    random_count: int,
) -> list[Puzzle]:
    """Choose the costliest puzzles followed by a deterministic random sample."""
    if hard_count < 1 or hard_count > len(puzzles):
        raise ValueError("hard_count must be between one and the puzzle count")
    if random_count < 0 or random_count > len(puzzles) - hard_count:
        raise ValueError("random_count exceeds the puzzles left after the hard sample")

    hard = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)[
        :hard_count
    ]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    return hard + random.Random(seed).sample(remaining, random_count)


def retain_shorter(
    incumbent: list[Instruction], candidate: list[Instruction]
) -> list[Instruction]:
    """Keep a candidate only when it strictly reduces instruction count."""
    return candidate if len(candidate) < len(incumbent) else incumbent


def solve_one(
    job: tuple[int, Puzzle, list[Instruction], int],
) -> tuple[int, str, list[Instruction], int, int]:
    """Generate, optimize, and replay one dynamic-schedule candidate."""
    index, puzzle, incumbent, seed_limit = job
    available_seed_limit = min(
        seed_limit,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        preserve_future_values=True,
    ).solve(
        puzzle,
        target_order=_easy_first_target_order(puzzle.targets),
        use_shallow=True,
        seed_limit=available_seed_limit,
        shared_factor_limit=2,
        dynamic_order=True,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate)
    simulate(puzzle, candidate)
    winner = retain_shorter(incumbent, candidate)
    return index, puzzle.puzzle_id, winner, len(candidate), len(incumbent)


def run_pilot(args: argparse.Namespace) -> None:
    """Write and validate a full submission retaining the incumbent off-sample."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    _, baseline_score = validate_submission(puzzles, args.baseline)

    sample = select_sample(
        puzzles,
        baseline,
        seed=args.seed,
        hard_count=args.hard_count,
        random_count=args.random_count,
    )
    selected = dict(baseline)
    jobs = (
        (
            index,
            puzzle,
            baseline[puzzle.puzzle_id],
            args.seed_limit,
        )
        for index, puzzle in enumerate(sample, 1)
    )
    wins = 0
    saved = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for completed, (index, puzzle_id, program, candidate_size, incumbent_size) in enumerate(
            pool.map(solve_one, jobs, chunksize=1), 1
        ):
            selected[puzzle_id] = program
            if candidate_size < incumbent_size:
                wins += 1
                saved += incumbent_size - candidate_size
            print(
                f"completed={completed}/{len(sample)} puzzle={puzzle_id} "
                f"candidate={candidate_size} incumbent={incumbent_size}",
                flush=True,
            )

    write_submission(
        args.output,
        ((puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles),
    )
    _, candidate_score = validate_submission(puzzles, args.output)
    print(
        f"DYNAMIC_PILOT baseline={baseline_score} candidate={candidate_score} "
        f"delta={candidate_score - baseline_score} saved={saved} wins={wins} "
        f"sample={len(sample)} workers={args.workers}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse reproducible pilot inputs and resource limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261255)
    parser.add_argument("--hard-count", type=int, default=8)
    parser.add_argument("--random-count", type=int, default=8)
    parser.add_argument("--seed-limit", type=int, default=40)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.hard_count < 1 or args.random_count < 0:
        parser.error("hard-count must be positive and random-count nonnegative")
    if args.seed_limit < 0 or args.workers < 1:
        parser.error("seed-limit must be nonnegative and workers must be positive")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
