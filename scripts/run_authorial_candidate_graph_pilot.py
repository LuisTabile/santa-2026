"""Measure recombination of locally generated candidate value graphs."""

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
BASELINE_PATH = ROOT / "artifacts" / "authorial-synthesis-milp-longer-pilot.csv"
ALTERNATE_PATHS = (
    ROOT / "artifacts" / "authorial-synthesis-expanded-radices.csv",
    ROOT / "artifacts" / "authorial-synthesis-pollard-factors.csv",
    ROOT / "artifacts" / "authorial-synthesis-expression-factors.csv",
    ROOT / "artifacts" / "authorial-synthesis-target-recipe-rewrites.csv",
    ROOT / "artifacts" / "authorial-synthesis-native-beam-pilot.csv",
    ROOT / "artifacts" / "authorial-synthesis-radices-256.csv",
    ROOT / "artifacts" / "authorial-synthesis-hard-target-schedule.csv",
    ROOT / "artifacts" / "authorial-synthesis-two-step-recipes.csv",
    ROOT / "artifacts" / "authorial-synthesis-value-dag-compacted.csv",
    ROOT / "artifacts" / "authorial-synthesis-best-producer-cones.csv",
    ROOT / "artifacts" / "authorial-synthesis-expanded-factors.csv",
    ROOT / "artifacts" / "authorial-synthesis-adaptive-basis32.csv",
    ROOT / "artifacts" / "authorial-synthesis-adaptive-radix.csv",
    ROOT / "artifacts" / "authorial-synthesis-dense-radix.csv",
    ROOT / "artifacts" / "authorial-synthesis-dynamic-order.csv",
    ROOT / "artifacts" / "authorial-synthesis-dynamic-seed16.csv",
    ROOT / "artifacts" / "authorial-synthesis-dynamic-seed8.csv",
    ROOT / "artifacts" / "authorial-synthesis-easy-first.csv",
    ROOT / "artifacts" / "authorial-synthesis-expanded-factor-merge.csv",
    ROOT / "artifacts" / "authorial-synthesis-future-retention.csv",
    ROOT / "artifacts" / "authorial-synthesis-persistent-closure.csv",
    ROOT / "artifacts" / "authorial-synthesis-radices-128.csv",
    ROOT / "artifacts" / "authorial-synthesis-reverse-anchor-sample.csv",
    ROOT / "artifacts" / "authorial-synthesis-seed40.csv",
    ROOT / "artifacts" / "authorial-synthesis-signed-radix128.csv",
    ROOT / "artifacts" / "authorial-synthesis-wide-radix.csv",
    ROOT / "artifacts" / "authorial-synthesis-factorized.csv",
    ROOT / "artifacts" / "authorial-synthesis-expression-factor-offsets.partial.csv",
    ROOT / "artifacts" / "authorial-synthesis-shared-expression-factors-cost2.partial.csv",
    ROOT / "artifacts" / "authorial-synthesis-shared-expression-factors-cost3.partial.csv",
    ROOT / "artifacts" / "authorial-synthesis-starting-value-radices.partial.csv",
    ROOT / "artifacts" / "authorial-synthesis-selective-radix.partial.csv",
    ROOT / "artifacts" / "authorial-synthesis-radix128.csv",
    ROOT / "artifacts" / "authorial-native-beam-parent-diverse-width256-seed20261316.csv",
)
OUTPUT_PATH = ROOT / "artifacts" / "authorial-synthesis-milp-longer-full.csv"
SEED = 20261213


def read_submission(path: Path) -> dict[str, list]:
    """Load locally generated programs indexed by puzzle ID."""
    import csv

    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def select_sample(
    puzzles,
    baseline,
    *,
    hard_count: int,
    hard_offset: int,
    random_count: int,
):
    """Choose the costliest authorial puzzles and a seeded random remainder."""
    hard = sorted(
        puzzles,
        key=lambda puzzle: len(baseline[puzzle.puzzle_id]),
        reverse=True,
    )[hard_offset : hard_offset + hard_count]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(SEED).shuffle(remaining)
    return hard + remaining[:random_count]


def select_explicit_sample(puzzles, puzzle_ids: list[str]):
    """Select requested puzzle IDs in the scored dataset's stable order."""
    puzzles_by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
    missing_ids = sorted(set(puzzle_ids).difference(puzzles_by_id))
    if missing_ids:
        raise ValueError(f"Unknown scored puzzle IDs: {missing_ids}")
    requested_ids = set(puzzle_ids)
    return [puzzle for puzzle in puzzles if puzzle.puzzle_id in requested_ids]


def resolve_alternate_paths(
    explicit_paths: list[Path] | None,
    *,
    baseline_only: bool,
) -> list[Path]:
    """Use explicit sources when supplied, otherwise use the default catalog."""
    if explicit_paths:
        return list(explicit_paths)
    return [] if baseline_only else list(ALTERNATE_PATHS)


def order_candidate_programs(programs, puzzle_id: str, seed: int, restart: int):
    """Return a deterministic producer-source ordering for one graph restart."""
    ordered = list(programs)
    if restart:
        random.Random(seed + restart + sum(puzzle_id.encode("ascii"))).shuffle(ordered)
    return ordered


def optimize_one(job: tuple) -> tuple[str, list, int, int]:
    """Rebuild a puzzle from the union of local arithmetic DAGs."""
    (
        puzzle,
        candidate_programs,
        strategy,
        time_limit,
        search_two_step,
        search_internal,
        internal_anchor_limit,
        internal_producer_limit,
        two_step_anchor_limit,
        producer_search_limit,
        schedule_beam_width,
        schedule_layer_state_limit,
        producer_order_restarts,
        rewrite_rounds,
        seed,
    ) = job
    candidate = list(candidate_programs[0])
    for round_index in range(rewrite_rounds):
        sources = [*candidate_programs]
        if candidate not in sources:
            sources.append(candidate)
        round_candidate = candidate
        for restart in range(producer_order_restarts):
            ordered_programs = order_candidate_programs(
                sources,
                puzzle.puzzle_id,
                seed + round_index * producer_order_restarts,
                restart,
            )
            trial = ValueDagCompactor.optimize_candidates(
                puzzle,
                ordered_programs,
                search_two_step_target_recipes=search_two_step,
                search_internal_rewrites=search_internal,
                internal_anchor_limit=internal_anchor_limit,
                internal_producer_limit=internal_producer_limit,
                two_step_anchor_limit=two_step_anchor_limit,
                producer_search_limit=producer_search_limit,
                producer_strategy=strategy,
                milp_time_limit=time_limit,
                schedule_beam_width=schedule_beam_width,
                schedule_layer_state_limit=schedule_layer_state_limit,
            )
            if len(trial) < len(round_candidate):
                round_candidate = trial
        if len(round_candidate) >= len(candidate):
            break
        candidate = round_candidate
    result = simulate(puzzle, candidate)
    if result.covered_targets != frozenset(puzzle.targets):
        raise AssertionError(f"Graph union lost target coverage for {puzzle.puzzle_id}")
    return puzzle.puzzle_id, candidate, len(candidate), len(candidate_programs[0])


def run_pilot(args: argparse.Namespace) -> None:
    """Run the fixed authorial graph-union ablation and validate its CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline_path = args.baseline or BASELINE_PATH
    output_path = args.output or OUTPUT_PATH
    alternate_paths = resolve_alternate_paths(
        args.alternate,
        baseline_only=args.baseline_only,
    )
    baseline = read_submission(baseline_path)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Authorial baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, baseline_path)
    alternates = [read_submission(path) for path in alternate_paths]
    for path, alternate in zip(alternate_paths, alternates, strict=True):
        if set(alternate) != puzzle_ids:
            raise ValueError(f"Authorial candidate IDs do not match for {path.name}")
        validate_submission(puzzles, path)

    if args.include_id:
        sample = select_explicit_sample(puzzles, args.include_id)
    else:
        sample = select_sample(
            puzzles,
            baseline,
            hard_count=args.hard_count,
            hard_offset=args.hard_offset,
            random_count=args.random_count,
        )
    selected = dict(baseline)
    if output_path.resolve() == baseline_path.resolve():
        raise ValueError("Output path must differ from the baseline path")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_submission(
        output_path,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    start = time.perf_counter()
    jobs = [
        (
            puzzle,
            [baseline[puzzle.puzzle_id]]
            + [candidate[puzzle.puzzle_id] for candidate in alternates],
            args.strategy,
            args.milp_time_limit,
            args.two_step,
            args.internal_rewrites,
            args.internal_anchor_limit,
            args.internal_producer_limit,
            args.two_step_anchor_limit,
            args.producer_search_limit,
            args.schedule_beam_width,
            args.schedule_layer_state_limit,
            args.producer_order_restarts,
            args.rewrite_rounds,
            args.seed,
        )
        for puzzle in sample
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(optimize_one, job) for job in jobs]
        for completed, future in enumerate(as_completed(futures), start=1):
            puzzle_id, candidate, candidate_size, baseline_size = future.result()
            if candidate_size < baseline_size:
                selected[puzzle_id] = candidate
            write_submission(
                output_path,
                [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
            )
            print(
                f"completed={completed}/{len(sample)} puzzle={puzzle_id} "
                f"baseline={baseline_size} candidate={candidate_size} "
                f"checkpoint={output_path}",
                flush=True,
            )

    write_submission(
        output_path,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, baseline_score = validate_submission(puzzles, baseline_path)
    _, candidate_score = validate_submission(puzzles, output_path)
    print(
        f"AUTHORIAL_GRAPH_UNION baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} sample={len(sample)} "
        f"strategy={args.strategy} schedule_beam_width={args.schedule_beam_width} "
        f"schedule_layer_state_limit={args.schedule_layer_state_limit} "
        f"seconds={time.perf_counter() - start:.2f}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse deterministic sample and worker limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Validated authorial baseline CSV")
    parser.add_argument("--output", type=Path, help="Output CSV for the synthesized candidate")
    parser.add_argument(
        "--alternate",
        type=Path,
        action="append",
        help="Additional locally generated candidate graph; may be supplied more than once",
    )
    parser.add_argument("--hard-count", type=int, default=10)
    parser.add_argument("--hard-offset", type=int, default=0)
    parser.add_argument("--random-count", type=int, default=10)
    parser.add_argument(
        "--include-id",
        action="append",
        default=[],
        help="Explicit scored puzzle ID to include; may be supplied more than once",
    )
    parser.add_argument("--seed", type=int, default=20261326)
    parser.add_argument("--producer-order-restarts", type=int, default=1)
    parser.add_argument("--rewrite-rounds", type=int, default=1)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--strategy", choices=("greedy", "milp"), default="greedy")
    parser.add_argument("--milp-time-limit", type=float, default=10.0)
    parser.add_argument("--internal-anchor-limit", type=int, default=128)
    parser.add_argument("--internal-producer-limit", type=int, default=8)
    parser.add_argument("--two-step-anchor-limit", type=int, default=256)
    parser.add_argument("--producer-search-limit", type=int, default=4)
    parser.add_argument(
        "--schedule-beam-width", type=int, default=0,
        help="Enable bounded topological schedule search; zero keeps the two default orders",
    )
    parser.add_argument("--schedule-layer-state-limit", type=int, default=256)
    parser.add_argument(
        "--two-step",
        action="store_true",
        help="Search for one generated helper before each target's final operation",
    )
    parser.add_argument(
        "--internal-rewrites",
        action="store_true",
        help="Search alternate one-step producers for shared non-target values",
    )
    parser.add_argument(
        "--baseline-only",
        action="store_true",
        help="Build the graph from the incumbent program only",
    )
    args = parser.parse_args()
    if (
        args.hard_count < 1
        or args.hard_offset < 0
        or args.random_count < 0
        or args.workers < 1
        or args.milp_time_limit <= 0
        or args.internal_anchor_limit < 1
        or args.internal_producer_limit < 1
        or args.two_step_anchor_limit < 1
        or args.producer_search_limit < 1
        or args.schedule_beam_width < 0
        or args.schedule_layer_state_limit < 1
        or args.producer_order_restarts < 1
        or args.rewrite_rounds < 1
    ):
        parser.error("hard-count and workers must be positive; random-count cannot be negative")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
