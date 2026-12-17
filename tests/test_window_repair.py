"""Tests for bounded, semantics-preserving local program synthesis."""

from __future__ import annotations

import unittest

from santa_elf.models import Instruction, Puzzle
from santa_elf.simulator import simulate
from santa_elf.window_repair import repair_window


class WindowRepairTests(unittest.TestCase):
    """Verify local replacements against the competition simulator."""

    def test_deletes_a_dead_instruction_between_required_targets(self) -> None:
        puzzle = Puzzle("dead_window", (2, 3), (5, 6), 20)
        program = (
            Instruction("+", 0, 1, 2),
            Instruction("*", 0, 1, 3),
            Instruction("+", 1, 1, 4),
        )

        result = repair_window(puzzle, program, 1, 2)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.replacement, ())
        repaired = program[:1] + result.replacement + program[2:]
        self.assertEqual(simulate(puzzle, repaired).covered_targets, frozenset({5, 6}))

    def test_preserves_target_hits_that_are_not_repeated_later(self) -> None:
        puzzle = Puzzle("window_target", (2, 3), (5, 6), 20)
        program = (
            Instruction("+", 0, 1, 2),
            Instruction("+", 1, 1, 3),
        )

        result = repair_window(puzzle, program, 0, 1)

        self.assertIsNone(result.replacement)
        self.assertIn(result.status, {"infeasible", "state_limit"})

    def test_suffix_target_hit_can_replace_a_target_hit_in_the_window(self) -> None:
        puzzle = Puzzle("repeated_target", (2, 3), (5, 6), 20)
        program = (
            Instruction("+", 0, 1, 2),
            Instruction("+", 0, 1, 3),
            Instruction("+", 1, 1, 4),
        )

        result = repair_window(puzzle, program, 0, 1)

        self.assertEqual(result.replacement, ())
        repaired = result.replacement + program[1:]
        self.assertEqual(simulate(puzzle, repaired).covered_targets, frozenset({5, 6}))

    def test_preserves_values_used_only_by_suffix_target_production(self) -> None:
        puzzle = Puzzle("suffix_target_liveness", (2, 3, 4), (6, 11), 100)
        program = (
            Instruction("+", 2, 2, 0),
            Instruction("+", 0, 1, 3),
            Instruction("+", 1, 1, 4),
        )

        result = repair_window(puzzle, program, 0, 1)

        self.assertIsNone(result.replacement)
        self.assertIn(result.status, {"infeasible", "state_limit"})

    def test_recreates_values_required_by_the_suffix(self) -> None:
        puzzle = Puzzle("live_out", (2, 3), (5, 6), 20)
        program = (
            Instruction("+", 0, 1, 2),
            Instruction("+", 0, 0, 3),
            Instruction("+", 1, 1, 4),
            Instruction("+", 0, 1, 5),
        )

        result = repair_window(puzzle, program, 0, 3, max_states=20_000)

        self.assertIsNotNone(result.replacement)
        self.assertLess(len(result.replacement or ()), 3)
        repaired = program[:0] + (result.replacement or ()) + program[3:]
        self.assertEqual(simulate(puzzle, repaired).covered_targets, frozenset(puzzle.targets))

    def test_reports_state_bound_without_returning_unproven_candidate(self) -> None:
        puzzle = Puzzle("state_bound", (2, 3), (5, 6), 100)
        program = (
            Instruction("+", 0, 1, 2),
            Instruction("*", 0, 1, 3),
            Instruction("+", 2, 3, 4),
        )

        result = repair_window(puzzle, program, 0, 3, max_states=1)

        self.assertEqual(result.status, "state_limit")
        self.assertIsNone(result.replacement)

    def test_rejects_invalid_window_bounds(self) -> None:
        puzzle = Puzzle("window_bounds", (2,), (4,), 8)
        program = (Instruction("*", 0, 0, 1),)

        for start, stop in ((-1, 1), (0, 0), (0, 2), (True, 1)):
            with self.subTest(start=start, stop=stop):
                with self.assertRaises(ValueError):
                    repair_window(puzzle, program, start, stop)


if __name__ == "__main__":
    unittest.main()
