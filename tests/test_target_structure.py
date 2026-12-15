"""Tests for approximate-product route discovery and synthesis."""

import unittest

from santa_elf.models import Instruction, Puzzle
from santa_elf.optimizer import ValueDagCompactor, _ValueProducer
from santa_elf.solver import BinaryConstructionSolver
from santa_elf.simulator import simulate
from santa_elf.target_structure import (
    ProductRoute,
    ProductSumRoute,
    ScaledDifferenceRoute,
    SharedDifferenceRoute,
    discover_product_routes,
    discover_product_sum_routes,
    discover_scaled_difference_routes,
    discover_shared_difference_routes,
    synthesize_product_candidate,
    synthesize_product_sum_candidate,
    synthesize_scaled_difference_candidate,
    synthesize_shared_difference_candidate,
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
    def test_internal_rewrites_add_alternative_shared_value_producers(self) -> None:
        puzzle = Puzzle("internal_rewrite", (1, 3, 4, 6), (42,), 100)
        program = [
            # The shared intermediate 7 is deliberately built as 3 + 4.
            # The existing start values also offer the alternate recipe 1 + 6.
            Instruction("+", 1, 2, 4),
            Instruction("*", 4, 3, 5),
        ]
        nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
            puzzle, (program,)
        )

        ValueDagCompactor._add_internal_rewrites(
            nodes,
            producers,
            {value_to_node[42]},
            value_to_node,
            puzzle.value_limit,
        )

        self.assertIn(
            _ValueProducer("+", value_to_node[1], value_to_node[6]),
            producers[value_to_node[7]],
        )

    def test_internal_rewrite_optimizer_keeps_the_candidate_valid(self) -> None:
        puzzle = Puzzle("internal_rewrite", (1, 3, 4, 6), (42,), 100)
        program = [Instruction("+", 1, 2, 4), Instruction("*", 4, 3, 5)]

        candidate = ValueDagCompactor.optimize_candidates(
            puzzle,
            (program,),
            search_internal_rewrites=True,
            producer_strategy="milp",
            milp_time_limit=0.25,
        )

        self.assertLessEqual(len(candidate), len(program))
        self.assertEqual(simulate(puzzle, candidate).covered_targets, frozenset(puzzle.targets))

    def test_two_product_discovery_finds_sum_and_difference(self) -> None:
        puzzle = Puzzle("two_products", (3,), (48, 120, 122, 142, 144, 290, 291), 1_000)

        routes = discover_product_sum_routes(puzzle, residual_limit=8)

        self.assertTrue(any(not route.subtract_second and route.residual == 0 for route in routes))
        self.assertTrue(any(route.subtract_second and route.residual == 0 for route in routes))
        for route in routes:
            first = route.first_left * route.first_right
            second = route.second_left * route.second_right
            combined = first - second if route.subtract_second else first + second
            self.assertEqual(route.target, combined + route.residual)

    def test_two_product_candidate_replays_and_never_exceeds_incumbent(self) -> None:
        puzzle = Puzzle("two_products", (3,), (48, 120, 122, 142, 144, 290, 291), 1_000)
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        routes = discover_product_sum_routes(puzzle, residual_limit=8)

        candidate = synthesize_product_sum_candidate(
            puzzle,
            baseline,
            routes,
            milp_time_limit=0.25,
        )

        replay = simulate(puzzle, candidate)
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))
        self.assertLessEqual(len(candidate), len(baseline))


class ScaledDifferenceRouteTests(unittest.TestCase):
    """Check multi-target difference identities and graph-level synthesis."""

    def test_discovery_finds_scaled_difference_across_targets(self) -> None:
        puzzle = Puzzle(
            "scaled_difference",
            (2, 3, 10),
            (60_000, 90_000, 100_000, 190_000),
            1_000_000,
        )

        routes = discover_scaled_difference_routes(
            puzzle,
            residual_limit=0,
            scale_limit=8,
            routes_per_target=16,
        )

        self.assertIn(
            ScaledDifferenceRoute(190_000, 100_000, 90_000, 60_000, 3, 1, 0),
            routes,
        )
        for route in routes:
            self.assertEqual(
                route.target,
                route.anchor
                + route.direction * route.scale * (route.left - route.right)
                + route.residual,
            )

    def test_synthesis_uses_target_dependencies_and_never_regresses(self) -> None:
        puzzle = Puzzle(
            "scaled_difference",
            (2, 3, 10),
            (60_000, 90_000, 100_000, 190_000),
            1_000_000,
        )
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        route = ScaledDifferenceRoute(190_000, 100_000, 90_000, 60_000, 3, 1, 0)

        candidate = synthesize_scaled_difference_candidate(puzzle, baseline, (route,))

        replay = simulate(puzzle, candidate)
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))
        self.assertLess(len(candidate), len(baseline))

    def test_synthesis_handles_negative_direction_and_signed_residual(self) -> None:
        puzzle = Puzzle(
            "scaled_difference_negative",
            (1, 2, 3),
            (10_001, 60_000, 90_000, 100_000),
            1_000_000,
        )
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        route = ScaledDifferenceRoute(10_001, 100_000, 90_000, 60_000, 3, -1, 1)

        candidate = synthesize_scaled_difference_candidate(puzzle, baseline, (route,))

        replay = simulate(puzzle, candidate)
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))
        self.assertLessEqual(len(candidate), len(baseline))

    def test_route_limits_are_validated(self) -> None:
        puzzle = Puzzle("invalid_scaled_difference", (2,), (10,), 100)

        with self.assertRaisesRegex(ValueError, "Search limits"):
            discover_scaled_difference_routes(puzzle, scale_limit=0)


class SharedDifferenceRouteTests(unittest.TestCase):
    """Check shared-modulus discovery and exact graph synthesis."""

    def test_discovery_finds_small_residuals_around_a_target_difference(self) -> None:
        puzzle = Puzzle(
            "shared_difference",
            (1,),
            (1_000_003, 2_000_003, 3_000_003, 4_000_003, 5_000_003),
            10_000_000,
        )

        routes = discover_shared_difference_routes(
            puzzle,
            residual_limit=4,
            minimum_modulus=100_000,
            minimum_consumers=3,
            modulus_limit=32,
        )

        self.assertIn(
            SharedDifferenceRoute(1_000_000, 2_000_003, 1_000_003, 3_000_003, 3, 3),
            routes,
        )
        for route in routes:
            self.assertEqual(
                route.target,
                route.quotient * route.modulus + route.residual,
            )

    def test_synthesis_replays_and_shortens_repeated_multiple_targets(self) -> None:
        puzzle = Puzzle(
            "shared_difference",
            (1,),
            tuple(
                quotient * 1_234_567_890_123 + 7
                for quotient in (1, 2, 7, 11, 19, 23, 41)
            ),
            10**18,
        )
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        routes = discover_shared_difference_routes(
            puzzle,
            residual_limit=16,
            minimum_modulus=100_000,
            minimum_consumers=3,
            modulus_limit=8,
        )

        candidate = synthesize_shared_difference_candidate(
            puzzle,
            baseline,
            routes,
            milp_time_limit=1.0,
        )

        replay = simulate(puzzle, candidate)
        self.assertEqual(replay.covered_targets, frozenset(puzzle.targets))
        self.assertLess(len(candidate), len(baseline))

    def test_discovery_rejects_invalid_limits(self) -> None:
        puzzle = Puzzle("invalid_shared_difference", (1,), (10, 20), 100)

        with self.assertRaisesRegex(ValueError, "Search limits"):
            discover_shared_difference_routes(puzzle, minimum_consumers=0)


if __name__ == "__main__":
    unittest.main()
