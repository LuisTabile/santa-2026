"""Evaluate shared approximate-product synthesis on scored puzzles."""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import time

from santa_elf.simulator import simulate
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)
from santa_elf.target_structure import (
    ProductRoute,
    discover_product_routes,
    synthesize_product_candidate,
)


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"
BASELINE_PATH = ROOT / "artifacts" / "authorial-independent-shape-offsets-expanded-pilot.csv"
OUTPUT_PATH = ROOT / "artifacts" / "authorial-shared-product-pilot.csv"


def read_submission(path: Path) -> dict[str, list]:
    """Load a CSV of programs by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, list, int]:
    """Synthesize and exactly replay one puzzle's product-structure candidate."""
    puzzle, baseline, routes, milp_time_limit = job
    candidate = synthesize_product_candidate(
        puzzle,
        baseline,
        routes,
        milp_time_limit=milp_time_limit,
    )
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate, len(routes)


def main() -> None:
    """Run a deterministic sample and retain only strict local improvements."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument("--limit", type=int, default=16)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--milp-time-limit", type=float, default=1.0)
    parser.add_argument("--residual-limit", type=int, default=256)
    parser.add_argument("--multiplier-limit", type=int, default=64)
    parser.add_argument("--hub-limit", type=int, default=24)
    parser.add_argument("--routes-per-target", type=int, default=8)
    parser.add_argument("--include-id", action="append", default=[])
    args = parser.parse_args()
    if (
        args.limit < 1
        or args.workers < 1
        or args.milp_time_limit <= 0
        or args.residual_limit < 0
        or args.multiplier_limit < 1
        or args.hub_limit < 1
        or args.routes_per_target < 1
    ):
        parser.error("sample and search limits are invalid")

    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    puzzle_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if set(baseline) != set(puzzle_by_id):
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, args.baseline)

    route_map = {
        puzzle.puzzle_id: discover_product_routes(
            puzzle,
            residual_limit=args.residual_limit,
            multiplier_limit=args.multiplier_limit,
            hub_limit=args.hub_limit,
            routes_per_target=args.routes_per_target,
        )
        for puzzle in puzzles
    }
    ranked = sorted(
        (puzzle for puzzle in puzzles if route_map[puzzle.puzzle_id]),
        key=lambda puzzle: (
            -len(route_map[puzzle.puzzle_id]),
            -len(baseline[puzzle.puzzle_id]),
            puzzle.puzzle_id,
        ),
    )
    sample_ids = {puzzle.puzzle_id for puzzle in ranked[: args.limit]}
    for puzzle_id in args.include_id:
        if puzzle_id not in puzzle_by_id:
            raise ValueError(f"Unknown puzzle ID: {puzzle_id}")
        if not route_map[puzzle_id]:
            raise ValueError(f"No product routes were found for {puzzle_id}")
        sample_ids.add(puzzle_id)
    sample = [puzzle for puzzle in puzzles if puzzle.puzzle_id in sample_ids]

    selected = dict(baseline)
    stats: dict[str, tuple[int, int, int]] = {}
    jobs = [
        (
            puzzle,
            baseline[puzzle.puzzle_id],
            route_map[puzzle.puzzle_id],
            args.milp_time_limit,
        )
        for puzzle in sample
    ]
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), start=1):
            puzzle_id, candidate, route_count = future.result()
            incumbent_count = len(selected[puzzle_id])
            if len(candidate) < incumbent_count:
                selected[puzzle_id] = candidate
            stats[puzzle_id] = (incumbent_count, len(selected[puzzle_id]), route_count)
            write_submission(
                args.output,
                [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
            )
            print(
                f"{completed}/{len(jobs)} {puzzle_id} routes={route_count} "
                f"baseline={incumbent_count} selected={len(selected[puzzle_id])}",
                flush=True,
            )

    _, baseline_score = validate_submission(puzzles, args.baseline)
    _, candidate_score = validate_submission(puzzles, args.output)
    wins = sum(after < before for before, after, _ in stats.values())
    print(
        f"SHARED_PRODUCT_PILOT baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins} sample={len(sample)} "
        f"seconds={time.perf_counter() - started:.2f} output={args.output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
