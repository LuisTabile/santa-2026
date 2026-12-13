"""Tests for approximate-product route discovery and synthesis."""

import unittest

from santa_elf.models import Puzzle
from santa_elf.solver import BinaryConstructionSolver
from santa_elf.simulator import simulate
from santa_elf.target_structure import (
    ProductRoute,
    discover_product_routes,
    synthesize_product_candidate,
)


class ProductRouteTests(unittest.TestCase):
    """Check exact near-product identities and replay-safe optimization."""

    def test_discovery_recovers_repeated_products_and_signed_residuals(self) -> None:
        puzzle = Puzzle("near_products", (3,), (120, 122, 142, 144), 1_000)

        routes = discover_product_routes(puzzle, residual_limit=8)

        self.assertIn(ProductRoute(120, 11, 11, 1, -1), routes)
        self.assertIn(ProductRoute(122, 11, 11, 1, 1), routes)
        self.assertIn(ProductRoute(142, 11, 13, 1, -1), routes)
        self.assertIn(ProductRoute(144, 11, 13, 1, 1), routes)

    def test_route_limits_are_validated(self) -> None:
        puzzle = Puzzle("invalid_limits", (2,), (4,), 10)

        with self.assertRaisesRegex(ValueError, "Search limits"):
            discover_product_routes(puzzle, hub_limit=0)

    def test_synthesized_candidate_replays_and_never_exceeds_incumbent(self) -> None:
        puzzle = Puzzle("near_products", (3,), (120, 122, 142, 144), 1_000)
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        routes = discover_product_routes(puzzle, residual_limit=8)

        candidate = synthesize_product_candidate(
            puzzle,
            baseline,
            routes,
            milp_time_limit=0.25,
        )

        replay = simulate(puzzle, candidate)
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))
        self.assertLessEqual(len(candidate), len(baseline))


if __name__ == "__main__":
    unittest.main()
