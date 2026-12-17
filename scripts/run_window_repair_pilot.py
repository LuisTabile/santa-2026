"""Run a bounded local instruction-window synthesis pilot."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random

from santa_elf.models import Instruction
from santa_elf.simulator import simulate
from santa_elf.submission import (
    load_program,
    load_puzzles,
    validate_submission,
    write_submission,
)
from santa_elf.window_repair import repair_window, trace_program


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Read an authorial candidate CSV keyed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def repair_program(
    puzzle,
    program: list[Instruction],
    *,
    max_window: int,
    window_budget: int,
    max_states: int,
    max_rewrites: int,
) -> tuple[list[Instruction], int, int]:
    """Test a deterministic spread of windows and retain exact improvements."""
    candidate = list(program)
    tested = 0
    rewrites = 0
    while rewrites < max_rewrites and tested < window_budget:
        trace = trace_program(puzzle, candidate)
        windows = [
            (start, start + size)
            for size in range(min(max_window, len(candidate)), 1, -1)
            for start in range(len(candidate) - size + 1)
        ]
        random.Random(sum(puzzle.puzzle_id.encode("ascii")) + rewrites).shuffle(windows)
        improved = False
        for start, stop in windows:
            if tested >= window_budget:
                break
            tested += 1
            result = repair_window(
                puzzle,
                candidate,
                start,
                stop,
                max_states=max_states,
                trace=trace,
            )
            if result.replacement is None:
                continue
            updated = candidate[:start] + list(result.replacement) + candidate[stop:]
            if len(updated) >= len(candidate):
                raise AssertionError("Window-repair operator accepted a non-improving block")
            simulate(puzzle, updated)
            candidate = updated
            trace_program(puzzle, candidate)
            rewrites += 1
            improved = True
            print(
                f"REWRITE {puzzle.puzzle_id} window={start}:{stop} "
                f"{stop-start}->{len(result.replacement)} states={result.states_visited}",
                flush=True,
            )
            break
        if not improved:
            break
    return candidate, tested, rewrites


def run(args: argparse.Namespace) -> None:
    """Run the frozen cost-ranked pilot and validate the retained full candidate."""
    puzzles = load_puzzles(args.puzzles)
    baseline = read_submission(args.baseline)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the official scored puzzle set")
    validate_submission(puzzles, args.baseline)
    if args.output.resolve() == args.baseline.resolve():
        raise ValueError("Output path must differ from the baseline")

    selected = sorted(
        puzzles,
        key=lambda puzzle: (-len(baseline[puzzle.puzzle_id]), puzzle.puzzle_id),
    )[: args.sample_count]
    candidate = dict(baseline)
    tested_windows = 0
    rewrites = 0
    for index, puzzle in enumerate(selected, 1):
        before = len(candidate[puzzle.puzzle_id])
        optimized, tested, accepted = repair_program(
            puzzle,
            candidate[puzzle.puzzle_id],
            max_window=args.max_window,
            window_budget=args.window_budget,
            max_states=args.max_states,
            max_rewrites=args.max_rewrites,
        )
        candidate[puzzle.puzzle_id] = optimized
        tested_windows += tested
        rewrites += accepted
        print(
            f"PROGRESS {index}/{len(selected)} {puzzle.puzzle_id} "
            f"{before}->{len(optimized)} windows={tested} rewrites={accepted}",
            flush=True,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_submission(
        args.output,
        [(puzzle.puzzle_id, candidate[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, baseline_score = validate_submission(puzzles, args.baseline)
    _, candidate_score = validate_submission(puzzles, args.output)
    print(
        f"WINDOW_REPAIR sample={len(selected)} windows={tested_windows} "
        f"rewrites={rewrites} baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score-candidate_score}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse explicit input, output, and bounded-search parameters."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--sample-count", type=int, default=8)
    parser.add_argument("--max-window", type=int, default=5)
    parser.add_argument("--window-budget", type=int, default=100)
    parser.add_argument("--max-states", type=int, default=2_000)
    parser.add_argument("--max-rewrites", type=int, default=4)
    args = parser.parse_args()
    if min(args.sample_count, args.max_window, args.window_budget, args.max_states, args.max_rewrites) < 1:
        parser.error("all search bounds must be positive")
    for path in (args.puzzles, args.baseline):
        if not path.is_file():
            parser.error(f"required input does not exist: {path}")
    return args


if __name__ == "__main__":
    run(parse_args())
