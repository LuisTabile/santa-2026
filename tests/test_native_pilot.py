"""Tests for deterministic native pilot input preparation."""

import unittest
from unittest.mock import patch
from argparse import Namespace

from santa_elf.models import Puzzle
from scripts.run_checkpointed_native_pilot import select_checkpointed_sample
from scripts.run_native_beam_pilot import encode_puzzle, run_pilot, select_sample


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


class CheckpointedSampleTests(unittest.TestCase):
    """Ensure hard-slice and random sample selection are reproducible."""

    def setUp(self) -> None:
        self.puzzles = tuple(
            Puzzle(f"puzzle_{index}", (2, 3), (5, 7), 100)
            for index in range(8)
        )
        self.baseline = {
            puzzle.puzzle_id: [None] * (100 - index)
            for index, puzzle in enumerate(self.puzzles)
        }

    def test_hard_offset_selects_requested_ranked_slice(self) -> None:
        selected = select_checkpointed_sample(
            self.puzzles,
            self.baseline,
            seed=10,
            hard_count=2,
            hard_offset=3,
            random_count=0,
        )

        self.assertEqual([puzzle.puzzle_id for puzzle in selected], ["puzzle_3", "puzzle_4"])

    def test_random_sample_is_deterministic_and_disjoint(self) -> None:
        kwargs = dict(seed=41, hard_count=2, hard_offset=1, random_count=4)
        first = select_checkpointed_sample(self.puzzles, self.baseline, **kwargs)
        second = select_checkpointed_sample(self.puzzles, self.baseline, **kwargs)
        selected_ids = [puzzle.puzzle_id for puzzle in first]

        self.assertEqual(selected_ids, [puzzle.puzzle_id for puzzle in second])
        self.assertEqual(len(selected_ids), len(set(selected_ids)))


class NativeSampleTests(unittest.TestCase):
    """Ensure native pilots can advance through cost-ranked cases safely."""

    def setUp(self) -> None:
        self.puzzles = tuple(
            Puzzle(f"native_{index}", (2, 3), (5, 7), 100)
            for index in range(8)
        )
        self.baseline = {
            puzzle.puzzle_id: [None] * (100 - index)
            for index, puzzle in enumerate(self.puzzles)
        }

    def test_hard_offset_selects_ranked_slice_and_random_cases_are_disjoint(self) -> None:
        selected = select_sample(
            self.puzzles,
            self.baseline,
            seed=1771,
            hard_count=2,
            hard_offset=3,
            random_count=4,
        )
        selected_ids = [puzzle.puzzle_id for puzzle in selected]

        self.assertEqual(selected_ids[:2], ["native_3", "native_4"])
        self.assertEqual(len(selected_ids), len(set(selected_ids)))


class NativePilotTimeoutTests(unittest.TestCase):
    """Ensure a slow puzzle keeps its valid authorial fallback."""

    def test_timed_out_search_retains_valid_baseline(self) -> None:
        from pathlib import Path
        import subprocess

        from santa_elf.models import Instruction

        puzzle = Puzzle("fixture", (2,), (3,), 100)
        baseline = {"fixture": [Instruction("+", 0, 0, 0)]}
        args = Namespace(
            baseline=Path("baseline.csv"),
            output=Path("candidate.csv"),
            seed=1,
            hard_count=1,
            hard_offset=0,
            random_count=0,
            width=1,
            depth=1,
            seeds=1,
            anchors=1,
            expansions=1,
            candidate_slack=0,
            candidate_limit=1,
            parent_diverse_beam=False,
            target_orders=("ascending",),
            puzzle_beams=(1,),
            puzzle_timeout=0.01,
        )

        with (
            patch("scripts.run_native_beam_pilot.load_puzzles", return_value=(puzzle,)),
            patch("scripts.run_native_beam_pilot.read_submission", return_value=baseline),
            patch("scripts.run_native_beam_pilot.validate_submission", return_value=(1, 1)),
            patch("scripts.run_native_beam_pilot.compile_solver"),
            patch("scripts.run_native_beam_pilot.subprocess.run", side_effect=subprocess.TimeoutExpired("native", 0.01)),
            patch("scripts.run_native_beam_pilot.write_submission") as write_submission,
        ):
            run_pilot(args)

        self.assertEqual(write_submission.call_args.args[1], [("fixture", baseline["fixture"])])


if __name__ == "__main__":
    unittest.main()
