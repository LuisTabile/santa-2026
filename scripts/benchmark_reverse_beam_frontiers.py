"""Measure deeper reverse-search frontiers on a fixed scored-puzzle sample."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles

PUZZLES_PATH = Path("data/puzzles.csv")
BASELINE_PATH = Path("artifacts/authorial-synthesis-hard-target-schedule.csv")
SAMPLE_IDS = (
    "scored_0022",
    "scored_0032",
    "scored_0008",
    "scored_0010",
    "scored_0001",
    "scored_0002",
    "scored_0057",
    "scored_0058",
    "scored_0297",
)
WORKERS = 4
SEARCHES = ((3, 32, True),)


def read_submission(path: Path) -> dict[str, list]:
    """Load programs keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job):
    """Synthesize one candidate using a specified reverse-search frontier."""
    puzzle, reverse_depth, beam_width, expression_anchors = job
    seed_limit = min(
        8,
        puzzle.value_limit,
        max(0, puzzle.registers - len(puzzle.starting_values) - 2),
    )
    candidate = BinaryConstructionSolver(
        reverse_depth=reverse_depth,
        reverse_beam_width=beam_width,
        persistent_expression_cost=2,
        expression_factor_search=True,
        preserve_future_values=True,
        include_starting_value_radices=True,
        include_reverse_expression_anchors=expression_anchors,
    ).solve(
        puzzle,
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return (
        puzzle.puzzle_id,
        reverse_depth,
        beam_width,
        expression_anchors,
        len(candidate),
    )


def main() -> None:
    """Compare bounded reverse-search frontiers against the local incumbent."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")

    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if any(puzzle_id not in puzzle_by_id for puzzle_id in SAMPLE_IDS):
        raise ValueError("Benchmark sample contains an unknown puzzle ID")
    sample = [puzzle_by_id[puzzle_id] for puzzle_id in SAMPLE_IDS]
    baseline_score = sum(len(baseline[puzzle.puzzle_id]) for puzzle in sample)
    print(f"sample={len(sample)} baseline={baseline_score}", flush=True)

    results = []
    jobs = [
        (puzzle, depth, width, expression_anchors)
        for depth, width, expression_anchors in SEARCHES
        for puzzle in sample
    ]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            print(f"completed={completed}/{len(jobs)} {result}", flush=True)

    for depth, width, expression_anchors in SEARCHES:
        selected = {
            puzzle_id: min(length, len(baseline[puzzle_id]))
            for (
                puzzle_id,
                result_depth,
                result_width,
                result_anchors,
                length,
            ) in results
            if result_depth == depth
            and result_width == width
            and result_anchors == expression_anchors
        }
        score = sum(selected.values())
        wins = sum(
            length < len(baseline[puzzle_id])
            for (
                puzzle_id,
                result_depth,
                result_width,
                result_anchors,
                length,
            ) in results
            if result_depth == depth
            and result_width == width
            and result_anchors == expression_anchors
        )
        print(
            f"depth={depth} beam={width} expression_anchors={expression_anchors} "
            f"saved={baseline_score - score} wins={wins}",
            flush=True,
        )


if __name__ == "__main__":
    main()
