"""Rebuild selected groups of incumbent intermediates from puzzle starts."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
import random

from santa_elf.models import Instruction, Puzzle
from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor
from santa_elf.simulator import simulate
from santa_elf.solver import BinaryConstructionSolver, _easy_first_target_order
from santa_elf.submission import load_program, load_puzzles, validate_submission, write_submission


ROOT = Path(__file__).resolve().parents[1]
PUZZLES_PATH = ROOT / "data" / "puzzles.csv"


def read_submission(path: Path) -> dict[str, list[Instruction]]:
    """Load candidate programs indexed by puzzle ID."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: load_program(row["program"]) for row in csv.DictReader(stream)}


def rank_intermediate_values(puzzle: Puzzle, program: list[Instruction]) -> list[int]:
    """Rank incumbent intermediates by how many later instructions consume them."""
    registers: list[int | None] = [None] * puzzle.registers
    registers[: len(puzzle.starting_values)] = puzzle.starting_values
    produced: set[int] = set()
    use_count: Counter[int] = Counter()
    for instruction in program:
        left = registers[instruction.source_a]
        right = registers[instruction.source_b]
        if left is None or right is None:
            raise ValueError("Cannot rank intermediates from an invalid incumbent")
        use_count[left] += 1
        use_count[right] += 1
        if instruction.operator == "+":
            value = left + right
        elif instruction.operator == "-":
            value = left - right
        elif instruction.operator == "*":
            value = left * right
        else:
            value = left // right
        registers[instruction.destination] = value
        produced.add(value)

    excluded = set(puzzle.starting_values) | set(puzzle.targets)
    return sorted(
        (value for value in produced if value not in excluded),
        key=lambda value: (-use_count[value], value.bit_length(), value),
    )


def select_anchor_groups(
    puzzle: Puzzle,
    program: list[Instruction],
    *,
    seed: int,
    group_size: int,
    group_count: int,
) -> list[tuple[int, ...]]:
    """Create disjoint deterministic groups from high-use incumbent intermediates."""
    ranked = rank_intermediate_values(puzzle, program)
    pool = ranked[: group_size * group_count * 2]
    random.Random(seed + sum(puzzle.puzzle_id.encode("ascii"))).shuffle(pool)
    return [
        tuple(sorted(pool[index : index + group_size]))
        for index in range(0, min(len(pool), group_size * group_count), group_size)
        if len(pool[index : index + group_size]) == group_size
    ]


def rebuild_with_anchors(puzzle: Puzzle, anchors: tuple[int, ...]) -> list[Instruction]:
    """Synthesize targets and anchors from starts, then remove unused anchors."""
    augmented = Puzzle(
        puzzle_id=f"{puzzle.puzzle_id}-group-rebuild",
        starting_values=puzzle.starting_values,
        targets=tuple(sorted(set(puzzle.targets) | set(anchors))),
        value_limit=puzzle.value_limit,
    )
    solver = BinaryConstructionSolver(
        reverse_depth=1,
        reverse_beam_width=4,
        preserve_future_values=True,
        include_starting_value_radices=True,
    )
    candidate = solver.solve(
        augmented,
        target_order=_easy_first_target_order(augmented.targets),
        use_shallow=False,
        seed_limit=0,
        shared_factor_limit=0,
    )
    candidate = DeadCodeEliminator.optimize(puzzle, candidate, strategy="greedy-cone")
    candidate = ValueDagCompactor.optimize(
        puzzle,
        candidate,
        search_two_step_target_recipes=True,
        two_step_anchor_limit=128,
    )
    simulate(puzzle, candidate)
    return candidate


def main() -> None:
    """Run deterministic grouped rebuilds and preserve the validated incumbent."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261321)
    parser.add_argument("--hard-count", type=int, default=4)
    parser.add_argument(
        "--include-id",
        action="append",
        default=[],
        help="Evaluate only these puzzle IDs; may be supplied more than once",
    )
    parser.add_argument("--group-size", type=int, default=3)
    parser.add_argument("--groups-per-puzzle", type=int, default=4)
    args = parser.parse_args()
    if min(args.hard_count, args.group_size, args.groups_per_puzzle) < 1:
        parser.error("hard-count, group-size, and groups-per-puzzle must be positive")
    if args.baseline.resolve() == args.output.resolve():
        parser.error("output must differ from baseline")

    puzzles = load_puzzles(PUZZLES_PATH)
    baseline = read_submission(args.baseline)
    if set(baseline) != {puzzle.puzzle_id for puzzle in puzzles}:
        raise ValueError("Baseline IDs do not match the scored puzzle set")
    _, baseline_score = validate_submission(puzzles, args.baseline)
    ranked = sorted(puzzles, key=lambda puzzle: (-len(baseline[puzzle.puzzle_id]), puzzle.puzzle_id))
    if args.include_id:
        by_id = {puzzle.puzzle_id: puzzle for puzzle in puzzles}
        missing = set(args.include_id).difference(by_id)
        if missing:
            raise ValueError(f"Unknown scored puzzle IDs: {sorted(missing)}")
        sample = [by_id[puzzle_id] for puzzle_id in args.include_id]
    else:
        sample = ranked[: args.hard_count]
    selected = dict(baseline)
    total_groups = wins = 0
    for index, puzzle in enumerate(sample, start=1):
        groups = select_anchor_groups(
            puzzle,
            baseline[puzzle.puzzle_id],
            seed=args.seed,
            group_size=args.group_size,
            group_count=args.groups_per_puzzle,
        )
        group_candidates = [baseline[puzzle.puzzle_id]]
        for group_index, anchors in enumerate(groups, start=1):
            candidate = rebuild_with_anchors(puzzle, anchors)
            group_candidates.append(candidate)
            total_groups += 1
            print(
                f"{index}/{len(sample)} {puzzle.puzzle_id} group={group_index}/{len(groups)} "
                f"anchors={len(anchors)} candidate={len(candidate)} "
                f"baseline={len(baseline[puzzle.puzzle_id])}",
                flush=True,
            )
        best = ValueDagCompactor.optimize_candidates(
            puzzle,
            group_candidates,
            search_two_step_target_recipes=True,
            search_internal_rewrites=True,
            internal_anchor_limit=128,
            internal_producer_limit=8,
            two_step_anchor_limit=128,
            producer_search_limit=4,
        )
        if len(best) < len(baseline[puzzle.puzzle_id]):
            selected[puzzle.puzzle_id] = best
            wins += 1
        write_submission(args.output, [(p.puzzle_id, selected[p.puzzle_id]) for p in puzzles])

    _, score = validate_submission(puzzles, args.output)
    print(
        f"GROUP_REBUILD baseline={baseline_score} candidate={score} "
        f"saved={baseline_score - score} wins={wins} groups={total_groups} "
        f"output={args.output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
