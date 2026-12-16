"""Tests for bounded exact register-state synthesis."""

from __future__ import annotations

import unittest

from santa_elf.exact_search import exact_shortest_program
from santa_elf.models import Puzzle
from santa_elf.simulator import simulate


class ExactShortestSearchTests(unittest.TestCase):
    """Check shortest-path guarantees and register-machine semantics."""

    def test_search_overwrites_a_live_register_when_shortest(self) -> None:
        puzzle = Puzzle("overwrite", (2, 3), (5,), 20)

        result = exact_shortest_program(puzzle)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(len(result.program or ()), 1)
        self.assertIn(result.program[0].destination, (0, 1))
        self.assertEqual(simulate(puzzle, result.program or ()).covered_targets, frozenset({5}))

    def test_reverse_subtraction_uses_matching_source_order(self) -> None:
        puzzle = Puzzle("reverse_subtraction", (3, 5), (2,), 20)

        result = exact_shortest_program(puzzle)

        self.assertEqual(result.status, "optimal")
        instruction = (result.program or ())[0]
        self.assertEqual((instruction.operator, instruction.source_a, instruction.source_b), ("-", 1, 0))
        self.assertEqual(simulate(puzzle, result.program or ()).covered_targets, frozenset({2}))

    def test_reverse_division_uses_matching_source_order(self) -> None:
        puzzle = Puzzle("reverse_division", (3, 6), (2,), 20)

        result = exact_shortest_program(puzzle)

        self.assertEqual(result.status, "optimal")
        instruction = (result.program or ())[0]
        self.assertEqual((instruction.operator, instruction.source_a, instruction.source_b), ("/", 1, 0))
        self.assertEqual(simulate(puzzle, result.program or ()).covered_targets, frozenset({2}))

    def test_search_tracks_targets_reached_before_they_are_overwritten(self) -> None:
        puzzle = Puzzle("coverage", (1, 2), (3, 4), 10)

        result = exact_shortest_program(puzzle)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(len(result.program or ()), 2)
        replay = simulate(puzzle, result.program or ())
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))

    def test_every_returned_instruction_is_legal_under_simulator(self) -> None:
        puzzle = Puzzle("legality", (1, 2), (3, 4, 5), 12)

        result = exact_shortest_program(puzzle, max_steps=5, max_states=50_000)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(len(result.program or ()), 3)
        self.assertEqual(simulate(puzzle, result.program or ()).covered_targets, frozenset(puzzle.targets))

    def test_state_limit_returns_without_claiming_optimality(self) -> None:
        puzzle = Puzzle("cutoff", (1, 2), (3, 4), 10)

        result = exact_shortest_program(puzzle, max_states=1)

        self.assertEqual(result.status, "state_limit")
        self.assertIsNone(result.program)
        self.assertLessEqual(result.states_visited, 1)

    def test_goal_discovery_obeys_state_limit(self) -> None:
        puzzle = Puzzle("goal_cutoff", (1, 2), (3,), 10)

        result = exact_shortest_program(puzzle, max_states=1)

        self.assertEqual(result.status, "state_limit")
        self.assertIsNone(result.program)
        self.assertLessEqual(result.states_visited, 1)

    def test_step_limit_is_reported_separately(self) -> None:
        puzzle = Puzzle("depth", (1, 2), (3,), 10)

        result = exact_shortest_program(puzzle, max_steps=0)

        self.assertEqual(result.status, "step_limit")
        self.assertIsNone(result.program)


if __name__ == "__main__":
    unittest.main()
