"""Run bounded native search one puzzle at a time with durable checkpoints."""

from __future__ import annotations

import argparse
import random
import subprocess
import time
from pathlib import Path

if __package__:
    from .run_native_beam_pilot import (
        EXECUTABLE_PATH,
        PUZZLES_PATH,
        compile_solver,
        encode_puzzle,
        parse_native_output,
        read_submission,
    )
else:
    from run_native_beam_pilot import (
        EXECUTABLE_PATH,
        PUZZLES_PATH,
        compile_solver,
        encode_puzzle,
        parse_native_output,
        read_submission,
    )
from santa_elf.models import Instruction
from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import load_puzzles, validate_submission, write_submission


def parse_args() -> argparse.Namespace:
    """Parse reproducible limits for checkpointed native search."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261277)
    parser.add_argument("--hard-count", type=int, default=1)
    parser.add_argument("--hard-offset", type=int, default=0)
    parser.add_argument("--random-count", type=int, default=23)
    parser.add_argument("--target-order", default="ascending")
    parser.add_argument("--width", type=int, default=32)
    parser.add_argument("--depth", type=int, default=6)
    parser.add_argument("--seeds", type=int, default=192)
    parser.add_argument("--anchors", type=int, default=384)
    parser.add_argument("--expansions", type=int, default=250_000)
    parser.add_argument("--candidate-slack", type=int, default=3)
    parser.add_argument("--candidate-limit", type=int, default=16)
    parser.add_argument("--puzzle-beam", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    if min(
        args.hard_count,
        args.width,
        args.depth,
        args.seeds,
        args.anchors,
        args.expansions,
        args.candidate_limit,
        args.puzzle_beam,
    ) < 1:
        parser.error("search limits must be positive")
    if args.hard_offset < 0 or args.random_count < 0 or args.timeout <= 0:
        parser.error("random count must be nonnegative and timeout must be positive")
    valid_order = args.target_order in {
        "ascending",
        "descending",
        "balanced-radix-cost",
    } or (
        args.target_order.startswith("random-")
        and args.target_order.removeprefix("random-").lstrip("-").isdigit()
    )
    if not valid_order:
        parser.error(
            "target order must be ascending, descending, balanced-radix-cost, "
            "or random-<integer-seed>"
        )
    return args


def select_checkpointed_sample(
    puzzles,
    baseline,
    *,
    seed: int,
    hard_count: int,
    hard_offset: int,
    random_count: int,
):
    """Select a deterministic ranked hard slice and seeded random cases."""
    ranked = sorted(puzzles, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)
    hard = ranked[hard_offset : hard_offset + hard_count]
    selected_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in selected_ids]
    random.Random(seed).shuffle(remaining)
    return hard + remaining[:random_count]


def run() -> None:
    """Search isolated puzzles, retaining verified gains after every case."""
    args = parse_args()
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    if args.output.resolve() == args.baseline.resolve():
        raise ValueError("Output path must differ from the baseline path")
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    _, baseline_score = validate_submission(puzzles, args.baseline)
    selected: dict[str, list[Instruction]] = dict(baseline)
    sample = select_checkpointed_sample(
        puzzles,
        baseline,
        seed=args.seed,
        hard_count=args.hard_count,
        hard_offset=args.hard_offset,
        random_count=args.random_count,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_submission(args.output, [(item.puzzle_id, selected[item.puzzle_id]) for item in puzzles])

    compile_solver()
    command = [
        str(EXECUTABLE_PATH),
        "--width", str(args.width),
        "--depth", str(args.depth),
        "--seeds", str(args.seeds),
        "--anchors", str(args.anchors),
        "--expansions", str(args.expansions),
        "--candidate-slack", str(args.candidate_slack),
        "--candidate-limit", str(args.candidate_limit),
        "--puzzle-beam", str(args.puzzle_beam),
    ]
    gains = 0
    timeouts = 0
    start_all = time.perf_counter()
    for index, puzzle in enumerate(sample, start=1):
        started = time.perf_counter()
        try:
            result = subprocess.run(
                command,
                input=encode_puzzle(puzzle, args.target_order) + "\n",
                check=False,
                capture_output=True,
                text=True,
                timeout=args.timeout,
            )
        except subprocess.TimeoutExpired:
            timeouts += 1
            print(
                f"{index}/{len(sample)} {puzzle.puzzle_id}: timeout after {args.timeout:.1f}s; "
                "retained baseline",
                flush=True,
            )
            continue
        if result.returncode:
            raise RuntimeError(f"Native search failed for {puzzle.puzzle_id}: {result.stderr}")
        candidates = parse_native_output(result.stdout)
        if set(candidates) != {puzzle.puzzle_id}:
            raise ValueError(f"Native solver returned an incomplete result for {puzzle.puzzle_id}")

        candidate = candidates[puzzle.puzzle_id]
        if len(candidate) <= len(baseline[puzzle.puzzle_id]) * 1.25:
            candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
            candidate = ValueDagCompactor.optimize(
                puzzle, candidate, search_two_step_target_recipes=True
            )
        simulate(puzzle, candidate)
        if len(candidate) < len(selected[puzzle.puzzle_id]):
            selected[puzzle.puzzle_id] = candidate
            gains += 1
            outcome = f"improved {len(baseline[puzzle.puzzle_id])}->{len(candidate)}"
        else:
            outcome = f"kept baseline ({len(baseline[puzzle.puzzle_id])})"

        # Persist a complete, valid candidate after each completed puzzle.
        write_submission(
            args.output,
            [(item.puzzle_id, selected[item.puzzle_id]) for item in puzzles],
        )
        print(
            f"{index}/{len(sample)} {puzzle.puzzle_id}: {outcome}; "
            f"elapsed={time.perf_counter() - started:.2f}s checkpoint={args.output}",
            flush=True,
        )

    _, score = validate_submission(puzzles, args.output)
    print(
        f"PILOT baseline={baseline_score} candidate={score} delta={score - baseline_score} "
        f"wins={gains} timeouts={timeouts} sample={len(sample)} "
        f"seconds={time.perf_counter() - start_all:.2f}",
        flush=True,
    )


if __name__ == "__main__":
    run()
