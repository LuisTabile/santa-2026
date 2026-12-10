"""Command-line interface for solving and validating competition files."""

from __future__ import annotations

import argparse

from .models import PuzzleError
from .simulator import ProgramError, simulate
from .solver import AuthorialSynthesisSolver
from .submission import (
    load_puzzles,
    load_program,
    merge_candidate_portfolios,
    validate_submission,
    write_submission,
)


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line parser."""
    parser = argparse.ArgumentParser(prog="santa-elf", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    solve = commands.add_parser("solve", help="Generate a solver-produced submission CSV")
    solve.add_argument("puzzles", help="Path to puzzles CSV")
    solve.add_argument("output", help="Destination submission CSV")
    validate = commands.add_parser("validate", help="Validate a submission CSV")
    validate.add_argument("puzzles", help="Path to puzzles CSV")
    validate.add_argument("submission", help="Path to submission CSV")
    merge = commands.add_parser("merge", help="Select the shortest verified portfolio programs")
    merge.add_argument("puzzles", help="Puzzle CSV")
    merge.add_argument("output", help="Destination submission CSV")
    merge.add_argument("portfolios", nargs="+", help="Public portfolio CSV files")
    merge.add_argument("--baseline", help="Optional validated submission CSV")
    replay = commands.add_parser("replay", help="Replay one JSON program against one puzzle CSV")
    replay.add_argument("puzzles", help="Puzzle CSV containing exactly the selected puzzle")
    replay.add_argument("puzzle_id", help="Puzzle ID to replay")
    replay.add_argument("program", help="JSON array of instructions")
    return parser


def main() -> int:
    """Run a command and return a process exit status."""
    args = build_parser().parse_args()
    try:
        puzzles = load_puzzles(args.puzzles)
        if args.command == "solve":
            solver = AuthorialSynthesisSolver()
            rows = []
            score = 0
            for puzzle in puzzles:
                program = solver.solve(puzzle)
                simulate(puzzle, program)
                rows.append((puzzle.puzzle_id, program))
                score += len(program)
            write_submission(args.output, rows)
            print(f"Wrote {len(rows)} programs ({score} total instructions) to {args.output}")
            return 0
        if args.command == "validate":
            results, score = validate_submission(puzzles, args.submission)
            print(f"Validated {len(results)} programs; total instructions: {score}")
            return 0
        if args.command == "merge":
            score, external_count = merge_candidate_portfolios(
                puzzles, args.portfolios, args.output, args.baseline
            )
            print(
                f"Wrote {len(puzzles)} verified programs ({score} instructions); "
                f"selected external programs for {external_count} puzzles"
            )
            return 0
        if args.command == "replay":
            selected = [puzzle for puzzle in puzzles if puzzle.puzzle_id == args.puzzle_id]
            if len(selected) != 1:
                raise PuzzleError(f"Expected exactly one puzzle with ID {args.puzzle_id}")
            result = simulate(selected[0], load_program(args.program))
            print(f"Valid: {result.instruction_count} instructions; covered {len(result.covered_targets)} targets")
            return 0
    except (OSError, PuzzleError, ProgramError) as error:
        print(f"Error: {error}")
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

