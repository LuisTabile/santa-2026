"""Compare authorial solver profiles on a deterministic scored-puzzle sample."""

from __future__ import annotations

import argparse
import csv
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from santa_elf.models import Puzzle
from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, validate_submission


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"


def _read_submission(path: Path) -> dict[str, list]:
    """Load authorial programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def _solve_profile(job: tuple[Puzzle, str, int]) -> tuple[str, str, int, int, float]:
    """Synthesize one profile candidate and replay it before reporting."""
    puzzle, profile, seed_limit = job
    started = time.perf_counter()
    solver_options = {
        "reverse_depth": 2,
        "reverse_beam_width": 16,
        "preserve_future_values": True,
        "include_starting_value_radices": True,
    }
    solve_options: dict[str, object] = {
        "target_order": _easy_first_target_order(puzzle.targets),
        "use_shallow": True,
        "seed_limit": min(
            seed_limit,
            puzzle.value_limit,
            max(0, puzzle.registers - len(puzzle.starting_values) - 2),
        ),
        "shared_factor_limit": 2,
    }

    if profile in {"offsets", "shared-offsets", "offsets-descending"}:
        solver_options.update(
            initial_expression_cost=3,
            persistent_expression_cost=2,
            expression_factor_search=True,
            expression_factor_offsets=True,
        )
    elif profile == "expression-factors":
        solver_options.update(
            initial_expression_cost=3,
            persistent_expression_cost=2,
            expression_factor_search=True,
        )
    elif profile.startswith("shared-factors-"):
        solve_options["shared_factor_limit"] = int(profile.removeprefix("shared-factors-"))
    elif profile.startswith("reverse-wide-"):
        depth = int(profile.removeprefix("reverse-wide-"))
        solver_options.update(
            reverse_depth=depth,
            reverse_beam_width=64,
            persistent_expression_cost=2,
            include_reverse_expression_anchors=True,
            reverse_anchor_limit=256,
        )

    if profile == "shared-offsets":
        solve_options["shared_expression_factor_limit"] = 2
    if profile in {"offsets-descending", "shared-offsets"}:
        solve_options["target_order"] = tuple(reversed(_easy_first_target_order(puzzle.targets)))
    if profile.startswith("dynamic"):
        solve_options["dynamic_order"] = True
    if profile == "dynamic-reuse-1":
        solve_options["dynamic_reuse_weight"] = 1
    elif profile == "dynamic-reuse-4":
        solve_options["dynamic_reuse_weight"] = 4

    candidate = BinaryConstructionSolver(**solver_options).solve(puzzle, **solve_options)
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, profile, len(candidate), 0, time.perf_counter() - started


def main() -> None:
    """Run bounded profiles against only the local authorial incumbent."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--hard-count", type=int, default=4)
    parser.add_argument("--profiles", default="offsets,shared-offsets,dynamic-reuse-1")
    parser.add_argument("--seed-limit", type=int, default=8)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.hard_count < 1 or args.seed_limit < 0 or args.workers < 1:
        parser.error("hard-count and workers must be positive; seed-limit must be nonnegative")

    profiles = tuple(part.strip() for part in args.profiles.split(",") if part.strip())
    allowed = {
        "baseline-profile",
        "offsets",
        "offsets-descending",
        "shared-offsets",
        "expression-factors",
        "shared-factors-0",
        "shared-factors-2",
        "shared-factors-4",
        "shared-factors-8",
        "reverse-wide-3",
        "reverse-wide-5",
        "dynamic",
        "dynamic-reuse-1",
        "dynamic-reuse-4",
    }
    if not profiles or set(profiles).difference(allowed):
        parser.error(f"profiles must be selected from: {', '.join(sorted(allowed))}")

    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = _read_submission(args.baseline)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Authorial baseline IDs do not match the scored puzzle set")
    _, baseline_score = validate_submission(puzzles, args.baseline)
    hardest = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)
    sample = hardest[: args.hard_count]
    jobs = [(puzzle, profile, args.seed_limit) for profile in profiles for puzzle in sample]

    started = time.perf_counter()
    results: list[tuple[str, str, int, int, float]] = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(_solve_profile, job) for job in jobs]
        for future in as_completed(futures):
            puzzle_id, profile, candidate_size, _, elapsed = future.result()
            baseline_size = len(baseline[puzzle_id])
            row = (puzzle_id, profile, candidate_size, baseline_size, elapsed)
            results.append(row)
            print(
                f"completed={len(results)}/{len(jobs)} profile={profile} puzzle={puzzle_id} "
                f"baseline={baseline_size} candidate={candidate_size} "
                f"delta={candidate_size - baseline_size} seconds={elapsed:.2f}",
                flush=True,
            )

    for profile in profiles:
        profile_rows = [row for row in results if row[1] == profile]
        saved = sum(max(0, row[3] - row[2]) for row in profile_rows)
        wins = sum(row[2] < row[3] for row in profile_rows)
        print(
            f"PROFILE={profile} baseline_sample={sum(row[3] for row in profile_rows)} "
            f"best_case_total={sum(min(row[2], row[3]) for row in profile_rows)} "
            f"saved={saved} wins={wins}/{len(profile_rows)} "
            f"seconds={sum(row[4] for row in profile_rows):.2f}",
            flush=True,
        )
    print(
        f"BASELINE_FULL_SCORE={baseline_score} sample={len(sample)} "
        f"wall_seconds={time.perf_counter() - started:.2f}",
        flush=True,
    )


if __name__ == "__main__":
    main()
