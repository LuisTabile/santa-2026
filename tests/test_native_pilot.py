"""Tests for deterministic native pilot input preparation."""

import unittest

from santa_elf.models import Puzzle
from scripts.run_native_beam_pilot import encode_puzzle


class NativePilotEncodingTests(unittest.TestCase):
    """Ensure randomized target traversals remain reproducible and complete."""

    def setUp(self) -> None:
        self.puzzle = Puzzle("encoding_fixture", (3, 5), (7, 11, 13, 17, 19), 100)

    def test_seeded_order_is_deterministic(self) -> None:
        first = encode_puzzle(self.puzzle, "random-1701")
        second = encode_puzzle(self.puzzle, "random-1701")

        self.assertEqual(first, second)

    def test_seeded_order_preserves_every_target_once(self) -> None:
        encoded = encode_puzzle(self.puzzle, "random-2909").split()
        start_count = int(encoded[3])
        target_count = int(encoded[4])
        target_start = 5 + start_count
        targets = tuple(map(int, encoded[target_start : target_start + target_count]))

        self.assertEqual(len(targets), len(self.puzzle.targets))
        self.assertEqual(set(targets), set(self.puzzle.targets))

    def test_unknown_target_order_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported target order"):
            encode_puzzle(self.puzzle, "randomized")


if __name__ == "__main__":
    unittest.main()
