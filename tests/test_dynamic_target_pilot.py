"""Tests for deterministic dynamic-target pilot selection and fallback rules."""

from __future__ import annotations

import unittest

from santa_elf.models import Instruction, Puzzle
from scripts.run_dynamic_target_pilot import retain_shorter, select_sample


class DynamicTargetPilotTests(unittest.TestCase):
    """Keep sampling reproducible and never replace an incumbent with a tie."""

    def setUp(self) -> None:
        self.puzzles = [
            Puzzle(f"puzzle_{index}", (2, 3), (5, 7), 100)
            for index in range(8)
        ]
        self.baseline = {
            puzzle.puzzle_id: [Instruction("+", 0, 1, 2)] * (index + 1)
            for index, puzzle in enumerate(self.puzzles)
        }

    def test_sample_is_reproducible_and_places_hard_puzzles_first(self) -> None:
        first = select_sample(self.puzzles, self.baseline, seed=91, hard_count=2, random_count=3)
        second = select_sample(self.puzzles, self.baseline, seed=91, hard_count=2, random_count=3)

        self.assertEqual(first, second)
        self.assertEqual([p.puzzle_id for p in first[:2]], ["puzzle_7", "puzzle_6"])
        self.assertEqual(len({p.puzzle_id for p in first}), 5)

    def test_sample_rejects_counts_that_exceed_available_puzzles(self) -> None:
        with self.assertRaisesRegex(ValueError, "random_count exceeds"):
            select_sample(self.puzzles, self.baseline, seed=1, hard_count=6, random_count=3)

    def test_only_a_strictly_shorter_candidate_replaces_the_incumbent(self) -> None:
        incumbent = [Instruction("+", 0, 1, 2), Instruction("+", 2, 1, 3)]
        shorter = [Instruction("+", 0, 1, 2)]
        tied = list(incumbent)
        longer = incumbent + [Instruction("+", 3, 1, 4)]

        self.assertIs(retain_shorter(incumbent, shorter), shorter)
        self.assertIs(retain_shorter(incumbent, tied), incumbent)
        self.assertIs(retain_shorter(incumbent, longer), incumbent)


if __name__ == "__main__":
    unittest.main()
