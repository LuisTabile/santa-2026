"""Run a frozen native-search pilot and independently replay every result."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random
import subprocess
import time

from santa_elf.models import Instruction
from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"
BASELINE_PATH = ROOT / "artifacts" / "authorial-synthesis-two-step-recipes.csv"
OUTPUT_PATH = ROOT / "artifacts" / "authorial-synthesis-native-beam-pilot.csv"
EXECUTABLE_PATH = ROOT / "artifacts" / "santa-beam.exe"


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Load candidate programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def encode_puzzle(puzzle) -> str:
    """Encode puzzle data for the standalone native search process."""
    fields = [
        puzzle.puzzle_id,
        str(puzzle.value_limit),
        str(puzzle.registers),
        str(len(puzzle.starting_values)),
        str(len(puzzle.targets)),
        *(str(value) for value in puzzle.starting_values),
        *(str(value) for value in puzzle.targets),
    ]
    return " ".join(fields)


def compile_solver() -> None:
    """Build the checked-in Rust solver with the installed compiler."""
    result = subprocess.run(
        ["rustc", "--edition=2021", "-O", str(ROOT / "native" / "santa_beam.rs"), "-o", str(EXECUTABLE_PATH)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(f"Native solver compilation failed:\n{result.stderr}")
    if result.stderr.strip():
        print(result.stderr.strip())


def parse_native_output(output: str) -> dict[str, list[Instruction]]:
    """Parse native programs into the same instruction type used by replay."""
    programs: dict[str, list[Instruction]] = {}
    for line in output.splitlines():
        puzzle_id, count, encoded = line.split("|", maxsplit=2)
        instructions = []
        if encoded:
            for item in encoded.split(";"):
                operator, left, right, destination = item.split(":")
                instructions.append(Instruction(operator, int(left), int(right), int(destination)))
        if len(instructions) != int(count) or puzzle_id in programs:
            raise ValueError(f"Malformed or duplicate native result for {puzzle_id}")
        programs[puzzle_id] = instructions
    return programs


def select_sample(puzzles, baseline, *, seed: int, hard_count: int, random_count: int):
    """Select the highest-cost puzzles plus a fixed random scored sample."""
    hard = sorted(puzzles, key=lambda item: len(baseline[item.puzzle_id]), reverse=True)[:hard_count]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(seed).shuffle(remaining)
    return hard + remaining[:random_count]


def run_pilot(args: argparse.Namespace) -> None:
    """Generate sample candidates, retain only strict gains, and validate CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(BASELINE_PATH)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Authorial baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, BASELINE_PATH)

    sample = select_sample(
        puzzles,
        baseline,
        seed=args.seed,
        hard_count=args.hard_count,
        random_count=args.random_count,
    )
    compile_solver()
    command = [
        str(EXECUTABLE_PATH),
        "--width", str(args.width),
        "--depth", str(args.depth),
        "--seeds", str(args.seeds),
        "--anchors", str(args.anchors),
        "--expansions", str(args.expansions),
    ]
    start = time.perf_counter()
    result = subprocess.run(
        command,
        input="\n".join(encode_puzzle(puzzle) for puzzle in sample) + "\n",
        check=False,
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - start
    if result.returncode:
        raise RuntimeError(f"Native search failed:\n{result.stderr}")
    candidates = parse_native_output(result.stdout)
    if set(candidates) != {puzzle.puzzle_id for puzzle in sample}:
        raise ValueError("Native solver did not return exactly one program per sampled puzzle")

    selected = dict(baseline)
    wins = 0
    losses = 0
    for puzzle in sample:
        candidate = candidates[puzzle.puzzle_id]
        if len(candidate) <= len(baseline[puzzle.puzzle_id]) * 1.25:
            candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
            candidate = ValueDagCompactor.optimize(
                puzzle,
                candidate,
                search_two_step_target_recipes=True,
            )
        simulate(puzzle, candidate)
        incumbent_size = len(baseline[puzzle.puzzle_id])
        candidate_size = len(candidate)
        if candidate_size < incumbent_size:
            selected[puzzle.puzzle_id] = candidate
            wins += 1
        elif candidate_size > incumbent_size:
            losses += 1
        print(
            f"{puzzle.puzzle_id}: baseline={incumbent_size} candidate={candidate_size} "
            f"selected={len(selected[puzzle.puzzle_id])}",
            flush=True,
        )

    write_submission(OUTPUT_PATH, [(p.puzzle_id, selected[p.puzzle_id]) for p in puzzles])
    _, baseline_score = validate_submission(puzzles, BASELINE_PATH)
    _, candidate_score = validate_submission(puzzles, OUTPUT_PATH)
    print(
        f"PILOT baseline={baseline_score} candidate={candidate_score} "
        f"delta={candidate_score - baseline_score} wins={wins} losses={losses} "
        f"sample={len(sample)} seconds={elapsed:.2f}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse reproducible pilot search limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--hard-count", type=int, default=10)
    parser.add_argument("--random-count", type=int, default=10)
    parser.add_argument("--width", type=int, default=32)
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--seeds", type=int, default=48)
    parser.add_argument("--anchors", type=int, default=96)
    parser.add_argument("--expansions", type=int, default=250_000)
    args = parser.parse_args()
    if min(args.hard_count, args.width, args.depth, args.seeds, args.anchors, args.expansions) < 1:
        parser.error("all search limits and the hard sample size must be positive")
    if args.random_count < 0:
        parser.error("the random sample size cannot be negative")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
