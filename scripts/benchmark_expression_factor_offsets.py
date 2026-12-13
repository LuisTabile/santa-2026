"""Measure expression-factor offsets with a controlled practice ablation."""

import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/practice_puzzles.csv")
INCUMBENT_PATH = Path("artifacts/practice-authorial-adaptive-radix.csv")
SAMPLE_PER_FAMILY = 1
FAMILIES = ("shared", "mixed", "multiplicative", "independent")
WORKERS = 4
SEED_LIMIT = 8


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, bool, int]:
    """Synthesize one puzzle with or without expression-factor offsets."""
    puzzle, use_offsets = job
    seed_limit = min(
        SEED_LIMIT,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        persistent_expression_cost=2,
        expression_factor_search=True,
        expression_factor_offsets=use_offsets,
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
    return puzzle.puzzle_id, use_offsets, len(candidate)


def main() -> None:
    """Compare both feature states on matched puzzles from each practice family."""
    puzzles = load_puzzles(PUZZLES_PATH)
    incumbent = read_submission(INCUMBENT_PATH)
    if set(incumbent) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Incumbent IDs do not match the practice puzzle set")
    metadata = {
        row["id"]: row
        for row in csv.DictReader(PUZZLES_PATH.open(encoding="utf-8", newline=""))
    }
    by_family: dict[str, list] = defaultdict(list)
    for puzzle in puzzles:
        family = metadata[puzzle.puzzle_id]["family"]
        if family in FAMILIES:
            by_family[family].append(puzzle)
    sample = []
    for family in FAMILIES:
        ranked = sorted(
            by_family[family],
            key=lambda puzzle: len(incumbent[puzzle.puzzle_id]),
            reverse=True,
        )
        sample.extend(ranked[:SAMPLE_PER_FAMILY])

    jobs = [(puzzle, use_offsets) for puzzle in sample for use_offsets in (False, True)]
    results: dict[tuple[str, bool], int] = {}
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), 1):
            puzzle_id, use_offsets, length = future.result()
            results[puzzle_id, use_offsets] = length
            print(
                f"{completed}/{len(jobs)} {puzzle_id} "
                f"offsets={use_offsets} candidate={length}",
                flush=True,
            )

    baseline_score = sum(len(incumbent[puzzle.puzzle_id]) for puzzle in sample)
    print(f"INCUMBENT_SAMPLE_SCORE={baseline_score}", flush=True)
    for use_offsets in (False, True):
        selected = {
            puzzle.puzzle_id: min(
                len(incumbent[puzzle.puzzle_id]),
                results[puzzle.puzzle_id, use_offsets],
            )
            for puzzle in sample
        }
        score = sum(selected.values())
        wins = sum(
            selected[puzzle.puzzle_id] < len(incumbent[puzzle.puzzle_id])
            for puzzle in sample
        )
        print(
            f"OFFSETS={use_offsets} selected_score={score} "
            f"saved={baseline_score - score} wins={wins}",
            flush=True,
        )


if __name__ == "__main__":
    main()
