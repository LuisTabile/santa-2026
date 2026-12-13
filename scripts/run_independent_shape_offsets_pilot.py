"""Test expression-factor offsets on scored puzzles with independent-like targets."""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import random

from santa_elf.families import has_independent_target_profile
from santa_elf.optimizer import DeadCodeEliminator
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"
PRACTICE_PATH = ROOT / "data" / "practice_puzzles.csv"
BASELINE_PATH = ROOT / "artifacts" / "authorial-synthesis-native-beam-expanded-pilot.csv"
OUTPUT_PATH = ROOT / "artifacts" / "authorial-independent-shape-offsets-pilot.csv"
SEED = 20261213


def read_submission(path: Path) -> dict[str, list]:
    """Read programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def audit_practice_rule() -> tuple[int, int, int, int]:
    """Measure independent-family precision and recall on labeled practice data."""
    family_by_id = {
        row["id"]: row["family"]
        for row in csv.DictReader(PRACTICE_PATH.open(encoding="utf-8", newline=""))
    }
    true_positive = false_positive = false_negative = 0
    for puzzle in load_puzzles(PRACTICE_PATH):
        predicted = has_independent_target_profile(puzzle)
        actual = family_by_id[puzzle.puzzle_id] == "independent"
        true_positive += predicted and actual
        false_positive += predicted and not actual
        false_negative += actual and not predicted
    return len(family_by_id), true_positive, false_positive, false_negative


def load_excluded_ids(paths: list[Path]) -> set[str]:
    """Read newline-delimited puzzle IDs from exclusion files."""
    excluded_ids: set[str] = set()
    for path in paths:
        with path.open(encoding="utf-8") as stream:
            excluded_ids.update(
                line.strip()
                for line in stream
                if line.strip() and not line.lstrip().startswith("#")
            )
    return excluded_ids


def select_sample(
    puzzles: list,
    baseline: dict[str, list],
    hard_count: int,
    random_count: int,
    hard_offset: int,
    excluded_ids: set[str],
    included_ids: list[str],
):
    """Select the hardest matching puzzles and a deterministic random remainder."""
    candidates = [
        puzzle
        for puzzle in puzzles
        if has_independent_target_profile(puzzle)
        and puzzle.puzzle_id not in excluded_ids
    ]
    if included_ids:
        by_id = {puzzle.puzzle_id: puzzle for puzzle in candidates}
        unknown = set(included_ids).difference(by_id)
        if unknown:
            raise ValueError(f"Included IDs do not match the target profile: {sorted(unknown)}")
        return [by_id[puzzle_id] for puzzle_id in included_ids]
    hard = sorted(candidates, key=lambda puzzle: len(baseline[puzzle.puzzle_id]), reverse=True)[
        hard_offset : hard_offset + hard_count
    ]
    hard_ids = {puzzle.puzzle_id for puzzle in hard}
    remainder = [puzzle for puzzle in candidates if puzzle.puzzle_id not in hard_ids]
    random.Random(SEED).shuffle(remainder)
    return hard + remainder[:random_count]


def solve_one(job: tuple) -> tuple[str, list, int]:
    """Synthesize and replay one expression-factor-offset candidate."""
    puzzle, expression_valued_offsets = job
    seed_limit = min(8, puzzle.value_limit, max(0, puzzle.registers - len(puzzle.starting_values) - 2))
    candidate = BinaryConstructionSolver(
        reverse_depth=2,
        reverse_beam_width=16,
        initial_expression_cost=3,
        persistent_expression_cost=2,
        expression_factor_search=True,
        expression_factor_offsets=True,
        expression_factor_expression_offsets=expression_valued_offsets,
        preserve_future_values=True,
        include_starting_value_radices=True,
    ).solve(
        puzzle,
        target_order=tuple(reversed(_easy_first_target_order(puzzle.targets))),
        use_shallow=True,
        seed_limit=seed_limit,
        shared_factor_limit=2,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    simulate(puzzle, candidate)
    return puzzle.puzzle_id, candidate, len(candidate)


def parse_args() -> argparse.Namespace:
    """Parse the matched sample and output settings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument("--hard-count", type=int, default=4)
    parser.add_argument("--hard-offset", type=int, default=0)
    parser.add_argument("--random-count", type=int, default=4)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument(
        "--expression-valued-offsets",
        action="store_true",
        help="Allow generated shallow expressions as target offsets",
    )
    parser.add_argument(
        "--exclude-id",
        action="append",
        default=[],
        help="Previously evaluated puzzle ID to skip; may be supplied more than once",
    )
    parser.add_argument(
        "--exclude-file",
        type=Path,
        action="append",
        default=[],
        help="UTF-8 text file with one previously evaluated puzzle ID per line",
    )
    parser.add_argument(
        "--include-id",
        action="append",
        default=[],
        help="Evaluate only this target-profile puzzle ID; may be supplied more than once",
    )
    args = parser.parse_args()
    if args.hard_count < 1 or args.hard_offset < 0 or args.random_count < 0 or args.workers < 1:
        parser.error("hard-count and workers must be positive; offsets and random counts cannot be negative")
    return args


def main() -> None:
    """Run the family-profile pilot and retain only exact strict improvements."""
    args = parse_args()
    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    puzzle_ids = {puzzle.puzzle_id for puzzle in puzzles}
    if set(baseline) != puzzle_ids:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    validate_submission(puzzles, args.baseline)

    practice_count, true_positive, false_positive, false_negative = audit_practice_rule()
    precision = true_positive / max(1, true_positive + false_positive)
    recall = true_positive / max(1, true_positive + false_negative)
    print(
        f"PRACTICE_RULE count={practice_count} precision={precision:.3f} "
        f"recall={recall:.3f} false_positive={false_positive} "
        f"false_negative={false_negative}",
        flush=True,
    )

    sample = select_sample(
        puzzles,
        baseline,
        args.hard_count,
        args.random_count,
        args.hard_offset,
        set(args.exclude_id) | load_excluded_ids(args.exclude_file),
        args.include_id,
    )
    selected = dict(baseline)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(solve_one, (puzzle, args.expression_valued_offsets))
            for puzzle in sample
        ]
        for completed, future in enumerate(as_completed(futures), start=1):
            puzzle_id, candidate, candidate_length = future.result()
            incumbent_length = len(baseline[puzzle_id])
            if candidate_length < incumbent_length:
                selected[puzzle_id] = candidate
            print(
                f"completed={completed}/{len(sample)} puzzle={puzzle_id} "
                f"candidate={candidate_length} baseline={incumbent_length}",
                flush=True,
            )

    write_submission(
        args.output,
        [(puzzle.puzzle_id, selected[puzzle.puzzle_id]) for puzzle in puzzles],
    )
    _, baseline_score = validate_submission(puzzles, args.baseline)
    _, candidate_score = validate_submission(puzzles, args.output)
    wins = sum(len(selected[puzzle.puzzle_id]) < len(baseline[puzzle.puzzle_id]) for puzzle in sample)
    print(
        f"INDEPENDENT_SHAPE_OFFSETS baseline={baseline_score} candidate={candidate_score} "
        f"saved={baseline_score - candidate_score} wins={wins} sample={len(sample)} "
        f"expression_valued_offsets={args.expression_valued_offsets} "
        f"output={args.output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
