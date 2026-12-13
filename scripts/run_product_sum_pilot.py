"""Evaluate locally mined two-product target routes on scored puzzles."""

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
    ProductSumRoute,
    discover_product_routes,
    discover_product_sum_routes,
    synthesize_product_sum_candidate,
)


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"


def read_submission(path: Path) -> dict[str, list]:
    """Load a candidate CSV indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def solve_one(job: tuple) -> tuple[str, list, int]:
    """Synthesize and replay one two-product candidate."""
    puzzle, incumbent, routes, milp_time_limit = job
    candidate = synthesize_product_sum_candidate(
        puzzle,
        incumbent,
        routes,
        milp_time_limit=milp_time_limit,
    )
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate, len(routes)


def main() -> None:
    """Run a deterministic high-cost sample and validate every output row."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--milp-time-limit", type=float, default=2.0)
    parser.add_argument("--residual-limit", type=int, default=256)
    parser.add_argument("--hub-limit", type=int, default=24)
    parser.add_argument("--routes-per-target", type=int, default=8)
    args = parser.parse_args()
    if (
        args.limit < 1
        or args.workers < 1
        or args.milp_time_limit <= 0
        or args.residual_limit < 0
        or args.hub_limit < 1
        or args.routes_per_target < 1
    ):
        parser.error("sample and search limits are invalid")

    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    if set(baseline) != set(by_id):
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, args.baseline)

    product_route_map = {
        puzzle.puzzle_id: discover_product_routes(
            puzzle,
            residual_limit=args.residual_limit,
            hub_limit=args.hub_limit,
            routes_per_target=args.routes_per_target,
        )
        for puzzle in puzzles
    }
    costliest = sorted(
        puzzles,
        key=lambda puzzle: (-len(baseline[puzzle.puzzle_id]), puzzle.puzzle_id),
    )
    costliest = [
        puzzle for puzzle in costliest if product_route_map[puzzle.puzzle_id]
    ][: args.limit]
    route_map = {
        puzzle.puzzle_id: discover_product_sum_routes(
            puzzle,
            residual_limit=args.residual_limit,
            hub_limit=args.hub_limit,
            routes_per_target=args.routes_per_target,
        )
        for puzzle in costliest
    }
    ranked = sorted(
        (puzzle for puzzle in costliest if route_map[puzzle.puzzle_id]),
        key=lambda puzzle: (
            -len(baseline[puzzle.puzzle_id]),
            -len(route_map[puzzle.puzzle_id]),
            puzzle.puzzle_id,
        ),
    )[: args.limit]
    if not ranked:
        raise ValueError("No two-product routes were found among the selected puzzles")

    selected = dict(baseline)
    jobs = [
        (
            puzzle,
            baseline[puzzle.puzzle_id],
            route_map[puzzle.puzzle_id],
            args.milp_time_limit,
        )
        for puzzle in ranked
    ]
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(solve_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), start=1):
            puzzle_id, candidate, route_count = future.result()
            incumbent_count = len(selected[puzzle_id])
            if len(candidate) < incumbent_count:
                selected[puzzle_id] = candidate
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
    wins = sum(
        len(selected[puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id])
        for puzzle in ranked
    )
    print(
        f"PRODUCT_SUM_PILOT baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins} sample={len(ranked)} "
        f"seconds={time.perf_counter() - started:.2f} output={args.output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
