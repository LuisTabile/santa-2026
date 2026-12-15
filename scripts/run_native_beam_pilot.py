"""Run a frozen native-search pilot and independently replay every result."""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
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


def encode_puzzle(puzzle, target_order: str) -> str:
    """Encode puzzle data with a reproducible target traversal order."""
    targets = tuple(puzzle.targets)
    if target_order == "descending":
        targets = tuple(reversed(targets))
    elif target_order == "balanced-radix-cost":
        targets = tuple(sorted(targets, key=balanced_radix_cost))
    elif target_order == "dependency-greedy":
        targets = dependency_greedy_order(puzzle)
    elif target_order.startswith("random-"):
        try:
            seed = int(target_order.removeprefix("random-"))
        except ValueError as error:
            raise ValueError(f"Invalid randomized target order: {target_order}") from error
        target_list = list(targets)
        random.Random(seed + sum(puzzle.puzzle_id.encode("ascii"))).shuffle(target_list)
        targets = tuple(target_list)
    elif target_order != "ascending":
        raise ValueError(f"Unsupported target order: {target_order}")
    fields = [
        puzzle.puzzle_id,
        str(puzzle.value_limit),
        str(puzzle.registers),
        str(len(puzzle.starting_values)),
        str(len(targets)),
        *(str(value) for value in puzzle.starting_values),
        *(str(value) for value in targets),
    ]
    return " ".join(fields)


def balanced_radix_cost(value: int, base: int = 32) -> tuple[int, int, int]:
    """Estimate signed Horner work by nonzero balanced-radix digits."""
    nonzero_digits = 0
    digit_count = 0
    while value:
        digit = value % base
        value //= base
        if digit > base // 2:
            digit -= base
            value += 1
        nonzero_digits += digit != 0
        digit_count += 1
    return nonzero_digits + digit_count, digit_count, value


def _is_one_step_target(target: int, available: set[int], value_limit: int) -> bool:
    """Check whether two available positive values can produce a target."""
    values = sorted(available)
    for left_index, left in enumerate(values):
        for right in values[: left_index + 1]:
            if left + right == target or abs(left - right) == target:
                return True
            if left <= value_limit // right and left * right == target:
                return True
            if left % right == 0 and left // right == target:
                return True
            if right % left == 0 and right // left == target:
                return True
    return False


def dependency_greedy_order(puzzle) -> tuple[int, ...]:
    """Prioritize targets that unlock more one-step target constructions."""
    remaining = set(puzzle.targets).difference(puzzle.starting_values)
    available = set(puzzle.starting_values)
    ordered: list[int] = []
    while remaining:
        def unlock_score(candidate: int) -> tuple[int, tuple[int, int, int], int]:
            sources = available | {candidate}
            unlocked = sum(
                target not in sources
                and _is_one_step_target(target, sources, puzzle.value_limit)
                for target in remaining
            )
            return (-unlocked, balanced_radix_cost(candidate), candidate)

        selected = min(remaining, key=unlock_score)
        ordered.append(selected)
        available.add(selected)
        remaining.remove(selected)
    return tuple(ordered)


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


def run_native_search(
    command: list[str],
    puzzle,
    target_order: str,
    puzzle_beam: int,
    timeout: float,
) -> tuple[subprocess.CompletedProcess[str], bool]:
    """Run one search, retaining any flushed checkpoint output on timeout."""
    search_command = [*command, "--puzzle-beam", str(puzzle_beam)]
    try:
        result = subprocess.run(
            search_command,
            input=encode_puzzle(puzzle, target_order) + "\n",
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result, False
    except subprocess.TimeoutExpired as error:
        def decode_output(output: str | bytes | None) -> str:
            if output is None:
                return ""
            if isinstance(output, bytes):
                return output.decode("utf-8", errors="replace")
            return output

        partial_stdout = decode_output(error.stdout or error.output)
        partial_stderr = decode_output(error.stderr)
        return subprocess.CompletedProcess(
            search_command,
            -1,
            partial_stdout,
            partial_stderr,
        ), True


def parse_native_output(
    output: str,
    *,
    allow_truncated_trailing_line: bool = False,
) -> dict[str, list[Instruction]]:
    """Parse native programs into the same instruction type used by replay."""
    programs: dict[str, list[Instruction]] = {}
    lines = output.splitlines(keepends=True)
    for index, raw_line in enumerate(lines):
        line_is_complete = raw_line.endswith(("\n", "\r"))
        if (
            allow_truncated_trailing_line
            and index == len(lines) - 1
            and not line_is_complete
        ):
            break
        line = raw_line.strip()
        if not line:
            continue
        puzzle_id, count, encoded = line.split("|", maxsplit=2)
        instructions = []
        if encoded:
            for item in encoded.split(";"):
                operator, left, right, destination = item.split(":")
                instructions.append(Instruction(operator, int(left), int(right), int(destination)))
        if len(instructions) != int(count):
            raise ValueError(f"Malformed native result for {puzzle_id}")
        incumbent = programs.get(puzzle_id)
        if incumbent is None or len(instructions) < len(incumbent):
            programs[puzzle_id] = instructions
    return programs


def select_sample(
    puzzles,
    baseline,
    *,
    seed: int,
    hard_count: int,
    hard_offset: int = 0,
    random_count: int,
):
    """Select the highest-cost puzzles plus a fixed random scored sample."""
    hard = sorted(
        puzzles,
        key=lambda item: len(baseline[item.puzzle_id]),
        reverse=True,
    )[hard_offset : hard_offset + hard_count]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in puzzles if puzzle.puzzle_id not in hard_ids]
    random.Random(seed).shuffle(remaining)
    return hard + remaining[:random_count]


def select_cost_profile_sample(
    puzzles,
    baseline,
    *,
    seed: int,
    hard_count: int,
    random_count: int,
    profile: str,
):
    """Select puzzles by input-only structural profile and incumbent cost."""
    if profile == "all":
        candidates = list(puzzles)
    elif profile == "all-many-targets":
        candidates = [puzzle for puzzle in puzzles if len(puzzle.targets) >= 10]
    elif profile == "independent-targets":
        candidates = [
            puzzle
            for puzzle in puzzles
            if len(puzzle.targets) >= 7
            and max(puzzle.targets) <= 16 * min(puzzle.targets)
        ]
    elif profile == "many-targets":
        candidates = [
            puzzle for puzzle in puzzles
            if len(puzzle.targets) >= 10 and len(baseline[puzzle.puzzle_id]) >= 300
        ]
    else:
        raise ValueError(f"Unsupported puzzle profile: {profile}")

    hard = sorted(
        candidates,
        key=lambda puzzle: len(baseline[puzzle.puzzle_id]),
        reverse=True,
    )[:hard_count]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remaining = [puzzle for puzzle in candidates if puzzle.puzzle_id not in hard_ids]
    random.Random(seed).shuffle(remaining)
    return hard + remaining[:random_count]


def run_pilot(args: argparse.Namespace) -> None:
    """Generate sample candidates, retain only strict gains, and validate CSV."""
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline_path = args.baseline or BASELINE_PATH
    output_path = args.output or OUTPUT_PATH
    baseline = read_submission(baseline_path)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Authorial baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, baseline_path)

    if args.include_id:
        by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
        missing = set(args.include_id).difference(by_id)
        if missing:
            raise ValueError(f"Unknown scored puzzle IDs: {sorted(missing)}")
        sample = [by_id[puzzle_id] for puzzle_id in args.include_id]
    elif args.profile == "all":
        sample = select_sample(
            puzzles,
            baseline,
            seed=args.seed,
            hard_count=args.hard_count,
            hard_offset=args.hard_offset,
            random_count=args.random_count,
        )
    else:
        sample = select_cost_profile_sample(
            puzzles,
            baseline,
            seed=args.seed,
            hard_count=args.hard_count,
            random_count=args.random_count,
            profile=args.profile,
        )
    compile_solver()
    command = [
        str(EXECUTABLE_PATH),
        "--width", str(args.width),
        "--depth", str(args.depth),
        "--seeds", str(args.seeds),
        "--anchors", str(args.anchors),
        "--lift-anchors", str(args.lift_anchors),
        "--expansions", str(args.expansions),
        "--candidate-slack", str(args.candidate_slack),
        "--candidate-limit", str(args.candidate_limit),
    ]
    if args.parent_diverse_beam:
        command.extend(["--parent-diverse-beam", "1"])
    if args.radix_fallbacks:
        command.extend(["--radix-fallbacks", "1"])
    if args.trace:
        command.extend(["--trace", "1"])
    checkpoint_interval = getattr(args, "checkpoint_interval", 0)
    if checkpoint_interval > 0:
        command.extend(["--checkpoint-interval", str(checkpoint_interval)])
    elapsed = 0.0
    selected = dict(baseline)
    selected_order = {puzzle.puzzle_id: "baseline" for puzzle in sample}
    selected_rank = {
        puzzle.puzzle_id: (len(baseline[puzzle.puzzle_id]), -1)
        for puzzle in sample
    }
    by_id = {puzzle.puzzle_id: puzzle for puzzle in sample}
    combinations = [
        (target_order, puzzle_beam)
        for target_order in args.target_orders
        for puzzle_beam in args.puzzle_beams
    ]
    combination_stats = {index: [0, 0] for index in range(len(combinations))}
    sample_started = time.perf_counter()
    workers = getattr(args, "workers", 1)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(
                run_native_search,
                command,
                puzzle,
                target_order,
                puzzle_beam,
                args.puzzle_timeout,
            ): (puzzle, combination_index, target_order, puzzle_beam)
            for puzzle in sample
            for combination_index, (target_order, puzzle_beam) in enumerate(combinations)
        }
        for future in as_completed(futures):
            puzzle, combination_index, target_order, puzzle_beam = futures[future]
            result, timed_out = future.result()
            if timed_out:
                print(
                    f"TIMEOUT puzzle={puzzle.puzzle_id} order={target_order} "
                    f"beam={puzzle_beam} seconds={args.puzzle_timeout}; checking emitted checkpoints",
                    flush=True,
                )
            if args.trace and result.stderr.strip():
                print(result.stderr.strip(), flush=True)
            if result.returncode and not timed_out:
                print(
                    f"SEARCH_FAILURE puzzle={puzzle.puzzle_id} order={target_order} "
                    f"beam={puzzle_beam}; retaining baseline; {result.stderr.strip()}",
                    flush=True,
                )
                continue
            parsed = parse_native_output(
                result.stdout,
                allow_truncated_trailing_line=timed_out,
            )
            if set(parsed) != {puzzle.puzzle_id}:
                print(
                    f"INVALID_NATIVE_OUTPUT puzzle={puzzle.puzzle_id} "
                    f"order={target_order} beam={puzzle_beam}; retaining baseline",
                    flush=True,
                )
                continue

            candidate = parsed[puzzle.puzzle_id]
            if len(candidate) <= len(baseline[puzzle.puzzle_id]) * 1.25:
                candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
                candidate = ValueDagCompactor.optimize(
                    puzzle,
                    candidate,
                    search_two_step_target_recipes=True,
                )
            simulate(puzzle, candidate)
            baseline_size = len(baseline[puzzle.puzzle_id])
            combination_stats[combination_index][0] += len(candidate) - baseline_size
            combination_stats[combination_index][1] += len(candidate) < baseline_size

            candidate_rank = (len(candidate), combination_index)
            if candidate_rank < selected_rank[puzzle.puzzle_id]:
                selected[puzzle.puzzle_id] = candidate
                selected_order[puzzle.puzzle_id] = f"{target_order}/beam{puzzle_beam}"
                selected_rank[puzzle.puzzle_id] = candidate_rank
    elapsed = time.perf_counter() - sample_started

    for combination_index, (target_order, puzzle_beam) in enumerate(combinations):
        order_score_delta, order_wins = combination_stats[combination_index]
        print(
            f"ORDER={target_order} beam={puzzle_beam} baseline_delta={order_score_delta} "
            f"strict_wins={order_wins} sample={len(sample)}",
            flush=True,
        )

    for puzzle in sample:
        incumbent_size = len(baseline[puzzle.puzzle_id])
        candidate_size = len(selected[puzzle.puzzle_id])
        print(
            f"{puzzle.puzzle_id}: baseline={incumbent_size} selected={candidate_size} "
            f"order={selected_order[puzzle.puzzle_id]}",
            flush=True,
        )

    write_submission(output_path, [(p.puzzle_id, selected[p.puzzle_id]) for p in puzzles])
    _, baseline_score = validate_submission(puzzles, baseline_path)
    _, candidate_score = validate_submission(puzzles, output_path)
    print(
        f"PILOT baseline={baseline_score} candidate={candidate_score} "
        f"delta={candidate_score - baseline_score} "
        f"wins={sum(selected_order[p.puzzle_id] != 'baseline' for p in sample)} "
        f"sample={len(sample)} orders={','.join(args.target_orders)} "
        f"hard_offset={args.hard_offset} "
        f"beams={','.join(map(str, args.puzzle_beams))} "
        f"parent_diverse={args.parent_diverse_beam} profile={args.profile} "
        f"seconds={elapsed:.2f}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse reproducible pilot search limits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Validated authorial submission CSV")
    parser.add_argument("--output", type=Path, help="Output CSV for the full authorial candidate")
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--hard-count", type=int, default=10)
    parser.add_argument("--hard-offset", type=int, default=0)
    parser.add_argument("--random-count", type=int, default=10)
    parser.add_argument(
        "--include-id",
        action="append",
        default=[],
        help="Evaluate only these puzzle IDs; may be repeated",
    )
    parser.add_argument(
        "--profile",
        choices=("all", "all-many-targets", "independent-targets", "many-targets"),
        default="all",
        help="Input-only puzzle profile for a focused cost-ranked sample",
    )
    parser.add_argument("--width", type=int, default=32)
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--seeds", type=int, default=48)
    parser.add_argument("--anchors", type=int, default=96)
    parser.add_argument(
        "--lift-anchors",
        type=int,
        default=0,
        help="Limit anchors used in quotient-lift factor/remainder pairs; 0 uses all anchors",
    )
    parser.add_argument("--expansions", type=int, default=250_000)
    parser.add_argument(
        "--puzzle-timeout",
        type=float,
        default=600.0,
        help="Maximum native-search seconds per puzzle before retaining its baseline",
    )
    parser.add_argument(
        "--target-orders",
        type=lambda value: tuple(part.strip() for part in value.split(",") if part.strip()),
        default=("ascending",),
        help="Comma-separated target traversal orders to compare",
    )
    parser.add_argument("--candidate-slack", type=int, default=2)
    parser.add_argument("--candidate-limit", type=int, default=8)
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Maximum number of independent puzzle searches to run concurrently",
    )
    parser.add_argument(
        "--checkpoint-interval",
        type=int,
        default=0,
        help="Emit a complete binary-suffix candidate after every N completed targets",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Print native per-target beam diagnostics to stderr",
    )
    parser.add_argument(
        "--puzzle-beams",
        type=lambda value: tuple(int(part) for part in value.split(",") if part),
        default=(1,),
        help="Comma-separated partial-puzzle beam widths to compare",
    )
    parser.add_argument(
        "--parent-diverse-beam",
        action="store_true",
        help="Retain one best child from each parent beam state before global fill",
    )
    parser.add_argument(
        "--radix-fallbacks",
        action="store_true",
        help="Compare shared positional-radix recipes when reverse search finds no path",
    )
    args = parser.parse_args()
    if min(args.hard_count, args.width, args.depth, args.seeds, args.anchors, args.expansions) < 1:
        parser.error("all search limits and the hard sample size must be positive")
    if args.workers < 1:
        parser.error("workers must be positive")
    if args.checkpoint_interval < 0:
        parser.error("checkpoint interval cannot be negative")
    if args.puzzle_timeout <= 0:
        parser.error("puzzle timeout must be positive")
    if args.hard_offset < 0 or args.random_count < 0:
        parser.error("hard offset and random sample size cannot be negative")
    supported_orders = {"ascending", "descending", "balanced-radix-cost", "dependency-greedy"}
    valid_orders = all(
        order in supported_orders
        or (
            order.startswith("random-")
            and order.removeprefix("random-").lstrip("-").isdigit()
        )
        for order in args.target_orders
    )
    if not args.target_orders or not valid_orders:
        parser.error(
            "target orders must be ascending, descending, balanced-radix-cost, dependency-greedy, "
            "or random-<integer-seed>"
        )
    if args.lift_anchors < 0:
        parser.error("lift anchor limit cannot be negative")
    if args.candidate_slack < 0 or args.candidate_limit < 1:
        parser.error("candidate slack must be nonnegative and beam limits must be positive")
    if not args.puzzle_beams or min(args.puzzle_beams) < 1:
        parser.error("puzzle beam widths must be positive")
    return args


if __name__ == "__main__":
    run_pilot(parse_args())
