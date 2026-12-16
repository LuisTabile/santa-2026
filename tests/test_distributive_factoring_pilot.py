"""Tests for explicit puzzle selection in the factoring pilot runner."""

from __future__ import annotations

import unittest

from santa_elf.models import Puzzle
from scripts.run_distributive_factoring_pilot import select_sample


class DistributiveFactoringPilotSelectionTests(unittest.TestCase):
    """Check deterministic, validated sample selection behavior."""

    def setUp(self) -> None:
        self.puzzles = [
            Puzzle("scored_a", (1, 2), (3,), 10),
            Puzzle("scored_b", (1, 3), (4,), 10),
            Puzzle("scored_c", (1, 4), (5,), 10),
        ]
        self.baseline = {
            "scored_a": [object()] * 2,
            "scored_b": [object()] * 5,
            "scored_c": [object()] * 3,
        }

    def test_explicit_ids_follow_dataset_order_and_deduplicate(self) -> None:
        sample = select_sample(
            self.puzzles,
            self.baseline,
            limit=1,
            include_ids=["scored_c", "scored_a", "scored_c"],
        )

        self.assertEqual(
            [puzzle.puzzle_id for puzzle in sample],
            ["scored_a", "scored_c"],
        )

    def test_unknown_explicit_ids_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown puzzle IDs.*unknown"):
            select_sample(
                self.puzzles,
                self.baseline,
                limit=1,
                include_ids=["unknown"],
            )

    def test_default_sample_uses_cost_ranking(self) -> None:
        sample = select_sample(self.puzzles, self.baseline, limit=2)

        self.assertEqual(
            [puzzle.puzzle_id for puzzle in sample],
            ["scored_b", "scored_c"],
        )


if __name__ == "__main__":
    unittest.main()
