"""Evaluate shared target-difference routes on the scored puzzle set."""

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
    SharedDifferenceRoute,
    discover_shared_difference_routes,
    synthesize_shared_difference_candidate,
)


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"


def read_submission(path: Path) -> dict[str, list]:
    """Load a candidate CSV indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def estimate_route_value(routes: tuple[SharedDifferenceRoute, ...]) -> int:
    """Rank puzzles by rough digit work removed across discovered routes."""
    grouped: dict[int, set[tuple[int, int, int]]] = {}
    for route in routes:
        grouped.setdefault(route.modulus, set()).add(
            (route.target, route.quotient, route.residual)
        )
    best = 0
    for members in grouped.values():
        saving = 0
        for target, quotient, residual in members:
            target_cost = target.bit_length() + target.bit_count()
            quotient_cost = quotient.bit_length() + quotient.bit_count()
            residual_cost = (
                abs(residual).bit_length() + abs(residual).bit_count()
                if residual
                else 0
            )
            saving += max(0, target_cost - quotient_cost - residual_cost - 3)
        best = max(best, saving)
    return best


def solve_one(job: tuple) -> tuple[str, list, int]:
    """Synthesize and replay one shared-difference candidate."""
    puzzle, incumbent, routes, milp_time_limit = job
    candidate = synthesize_shared_difference_candidate(
        puzzle,
        incumbent,
        routes,
        milp_time_limit=milp_time_limit,
    )
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate, len(routes)


def main() -> None:
    """Run a deterministic high-potential pilot and validate each checkpoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--milp-time-limit", type=float, default=2.0)
    parser.add_argument("--residual-limit", type=int, default=16)
    parser.add_argument("--minimum-modulus", type=int, default=64)
    parser.add_argument("--minimum-consumers", type=int, default=3)
    parser.add_argument("--modulus-limit", type=int, default=16)
    args = parser.parse_args()
    if (
        args.limit < 1
        or args.workers < 1
        or args.milp_time_limit <= 0
        or args.residual_limit < 0
        or args.minimum_modulus < 1
        or args.minimum_consumers < 1
        or args.modulus_limit < 1
    ):
        parser.error("Sample and search limits are invalid")

    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    if args.output.resolve() == args.baseline.resolve():
        raise ValueError("Output path must differ from the baseline path")
    validate_submission(puzzles, args.baseline)

    route_map = {
        puzzle.puzzle_id: discover_shared_difference_routes(
            puzzle,
            residual_limit=args.residual_limit,
            minimum_modulus=args.minimum_modulus,
            minimum_consumers=args.minimum_consumers,
            modulus_limit=args.modulus_limit,
        )
        for puzzle in puzzles
    }
    eligible = [
        puzzle
        for puzzle in puzzles
        if route_map[puzzle.puzzle_id]
    ]
    ranked = sorted(
        eligible,
        key=lambda puzzle: (
            -estimate_route_value(route_map[puzzle.puzzle_id]),
            -len(baseline[puzzle.puzzle_id]),
            puzzle.puzzle_id,
        ),
    )[: args.limit]
    if not ranked:
        raise ValueError("No shared target-difference routes were found")

    selected = dict(baseline)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_submission(
        args.output,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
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
            if len(candidate) < len(selected[puzzle_id]):
                selected[puzzle_id] = candidate
            write_submission(
                args.output,
                [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
            )
            print(
                f"{completed}/{len(jobs)} {puzzle_id} routes={route_count} "
                f"baseline={len(baseline[puzzle_id])} selected={len(selected[puzzle_id])}",
                flush=True,
            )

    _, baseline_score = validate_submission(puzzles, args.baseline)
    _, candidate_score = validate_submission(puzzles, args.output)
    wins = sum(
        len(selected[puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id])
        for puzzle in ranked
    )
    print(
        f"SHARED_DIFFERENCE baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins} eligible={len(eligible)} "
        f"sample={len(ranked)} seconds={time.perf_counter() - started:.2f} "
        f"output={args.output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
