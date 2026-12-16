"""Tests for puzzle parsing, arithmetic semantics, baseline solving, and CSV validation."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from santa_elf.families import has_independent_target_profile
from santa_elf.models import Instruction, Puzzle, PuzzleError
from santa_elf.optimizer import DeadCodeEliminator, ValueDagCompactor, _ValueNode
from santa_elf.simulator import ProgramError, simulate
from santa_elf.solver import (
    AuthorialSynthesisSolver,
    BinaryConstructionSolver,
    _easy_first_target_order,
    _windowed_signed_binary_digits,
)
from santa_elf.submission import (
    load_puzzles,
    merge_candidate_portfolios,
    validate_submission,
    write_submission,
)


class SimulatorTests(unittest.TestCase):
    def test_worked_example_covers_targets(self) -> None:
        puzzle = Puzzle("example_0001", (3,), (1, 2, 5, 8), 9)
        program = [Instruction("/", 0, 0, 1), Instruction("-", 0, 1, 2),
                   Instruction("+", 0, 2, 3), Instruction("+", 0, 3, 4)]
        result = simulate(puzzle, program)
        self.assertEqual(result.covered_targets, frozenset({1, 2, 5, 8}))

    def test_destination_can_overwrite_source(self) -> None:
        puzzle = Puzzle("overwrite", (3,), (6,), 6)
        result = simulate(puzzle, [Instruction("+", 0, 0, 0)])
        self.assertEqual(result.final_registers[0], 6)

    def test_initial_target_counts_without_instructions(self) -> None:
        puzzle = Puzzle("initial", (2, 4), (2, 4), 4)
        self.assertEqual(simulate(puzzle, []).instruction_count, 0)

    def test_undefined_source_is_rejected(self) -> None:
        puzzle = Puzzle("undefined", (2,), (3,), 3)
        with self.assertRaisesRegex(ProgramError, "undefined"):
            simulate(puzzle, [Instruction("+", 0, 1, 2)])

    def test_subtraction_must_stay_positive(self) -> None:
        puzzle = Puzzle("subtract", (2, 2), (1,), 2)
        with self.assertRaisesRegex(ProgramError, "positive"):
            simulate(puzzle, [Instruction("-", 0, 1, 2)])

    def test_division_must_be_exact(self) -> None:
        puzzle = Puzzle("divide", (3, 2), (1,), 3)
        with self.assertRaisesRegex(ProgramError, "exact"):
            simulate(puzzle, [Instruction("/", 0, 1, 2)])

    def test_intermediate_value_limit_is_enforced(self) -> None:
        puzzle = Puzzle("limit", (3,), (3,), 3)
        with self.assertRaisesRegex(ProgramError, "value_limit"):
            simulate(puzzle, [Instruction("+", 0, 0, 1)])


class SolverTests(unittest.TestCase):
    def test_independent_target_profile_uses_only_target_range_and_count(self) -> None:
        narrow = Puzzle("narrow-targets", (3, 7), tuple(range(100, 108)), 1_000)
        wide = Puzzle(
            "wide-targets",
            (3, 7),
            (100, 1_000, 10_000, 50_000, 100_000, 200_000, 300_000),
            500_000,
        )
        short = Puzzle("short-target-list", (3, 7), (100, 101, 102, 103, 104, 105), 1_000)

        self.assertTrue(has_independent_target_profile(narrow))
        self.assertFalse(has_independent_target_profile(wide))
        self.assertFalse(has_independent_target_profile(short))

    def test_value_dag_compactor_shares_duplicate_intermediate_values(self) -> None:
        puzzle = Puzzle("duplicate-value-dag", (1, 2), (3, 6), 10)
        program = [
            Instruction("+", 0, 1, 2),
            Instruction("+", 0, 1, 3),
            Instruction("+", 2, 3, 4),
        ]

        compacted = ValueDagCompactor.optimize(puzzle, program)

        self.assertEqual(len(compacted), 2)
        self.assertEqual(
            simulate(puzzle, compacted).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_value_dag_compactor_keeps_original_when_no_shorter(self) -> None:
        puzzle = Puzzle("already-compact-value-dag", (2,), (4,), 10)
        program = [Instruction("*", 0, 0, 1)]

        self.assertEqual(ValueDagCompactor.optimize(puzzle, program), program)

    def test_value_dag_pressure_schedule_is_topological(self) -> None:
        nodes = [
            _ValueNode(1),
            _ValueNode(2),
            _ValueNode(3, "+", 0, 1),
            _ValueNode(5, "+", 2, 1),
            _ValueNode(4, "*", 1, 1),
            _ValueNode(9, "+", 3, 4),
        ]
        retained = set(range(len(nodes)))

        schedule = ValueDagCompactor._pressure_order(nodes, retained)
        positions = {node_id: position for position, node_id in enumerate(schedule)}

        self.assertEqual(set(schedule), {2, 3, 4, 5})
        for node_id in schedule:
            for dependency in (nodes[node_id].left, nodes[node_id].right):
                if dependency in positions:
                    self.assertLess(positions[dependency], positions[node_id])

    def test_value_dag_beam_returns_bounded_deterministic_topological_orders(self) -> None:
        nodes = [
            _ValueNode(1), _ValueNode(2), _ValueNode(4),
            _ValueNode(3, "+", 0, 1),
            _ValueNode(6, "+", 1, 2),
            _ValueNode(5, "+", 0, 2),
            _ValueNode(11, "+", 4, 5),
        ]
        retained = set(range(len(nodes)))

        orders = ValueDagCompactor._beam_topological_orders(
            nodes, retained, width=8, layer_state_limit=256
        )
        repeated = ValueDagCompactor._beam_topological_orders(
            nodes, retained, width=8, layer_state_limit=256
        )

        self.assertEqual(orders, repeated)
        self.assertGreater(len(orders), 1)
        self.assertLessEqual(len(orders), 8)
        single_path = ValueDagCompactor._beam_topological_orders(
            nodes, retained, width=8, layer_state_limit=1
        )
        self.assertLessEqual(len(single_path), 1)
        operation_ids = {3, 4, 5, 6}
        for order in orders:
            self.assertEqual(set(order), operation_ids)
            positions = {node_id: index for index, node_id in enumerate(order)}
            for node_id in order:
                for dependency in (nodes[node_id].left, nodes[node_id].right):
                    if dependency in positions:
                        self.assertLess(positions[dependency], positions[node_id])

        def peak_live_values(order: list[int]) -> int:
            remaining_uses = {node_id: 0 for node_id in retained}
            for operation in operation_ids:
                for dependency in (nodes[operation].left, nodes[operation].right):
                    if dependency is not None:
                        remaining_uses[dependency] += 1
            live = {node_id for node_id in (0, 1, 2) if remaining_uses[node_id]}
            peak = len(live)
            for operation in order:
                for dependency in (nodes[operation].left, nodes[operation].right):
                    if dependency is not None:
                        remaining_uses[dependency] -= 1
                        if not remaining_uses[dependency]:
                            live.discard(dependency)
                if remaining_uses[operation]:
                    live.add(operation)
                peak = max(peak, len(live))
            return peak

        self.assertEqual(peak_live_values(orders[0]), min(map(peak_live_values, orders)))

    def test_value_dag_beam_compiles_and_replays_branching_graph(self) -> None:
        puzzle = Puzzle("beam-schedule-replay", (1, 2, 4), (11,), 100)
        nodes = [
            _ValueNode(1), _ValueNode(2), _ValueNode(4),
            _ValueNode(3, "+", 0, 1),
            _ValueNode(6, "+", 1, 2),
            _ValueNode(5, "+", 0, 2),
            _ValueNode(11, "+", 4, 5),
        ]
        retained = set(range(len(nodes)))
        orders = ValueDagCompactor._beam_topological_orders(
            nodes, retained, width=8, layer_state_limit=256
        )

        compiled = [
            ValueDagCompactor._compile_schedule(puzzle, nodes, retained, order)
            for order in orders
        ]
        replayable = [program for program in compiled if program is not None]

        self.assertTrue(replayable)
        for program in replayable:
            self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({11}))

    def test_value_dag_compactor_validates_schedule_beam_limits(self) -> None:
        puzzle = Puzzle("beam-limit-validation", (2,), (4,), 10)
        program = [Instruction("*", 0, 0, 1)]

        with self.assertRaisesRegex(ValueError, "Schedule beam width"):
            ValueDagCompactor.optimize_candidates(
                puzzle, (program,), schedule_beam_width=-1
            )
        with self.assertRaisesRegex(ValueError, "Schedule beam width"):
            ValueDagCompactor.optimize_candidates(
                puzzle, (program,), schedule_beam_width=1,
                schedule_layer_state_limit=0,
            )

    def test_value_dag_compactor_can_select_a_shorter_alternate_producer(self) -> None:
        puzzle = Puzzle("alternate-value-producer", (2, 3, 10), (7, 70), 100)
        program = [
            Instruction("+", 0, 1, 3),
            Instruction("+", 3, 0, 4),
            Instruction("-", 2, 1, 5),
            Instruction("*", 4, 2, 6),
        ]

        compacted = ValueDagCompactor.optimize(puzzle, program)

        self.assertEqual(len(compacted), 2)
        self.assertEqual(
            simulate(puzzle, compacted).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_value_dag_compactor_merges_local_candidate_producers(self) -> None:
        puzzle = Puzzle("candidate-graph-union", (2, 3, 10), (7, 70), 100)
        first = [
            Instruction("+", 0, 1, 3),
            Instruction("+", 3, 0, 4),
            Instruction("-", 2, 1, 5),
            Instruction("*", 4, 2, 6),
        ]
        second = [
            Instruction("-", 2, 1, 3),
            Instruction("*", 3, 2, 4),
        ]

        nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
            puzzle, (first, second)
        )
        self.assertEqual(len(producers[value_to_node[7]]), 2)

        compacted = ValueDagCompactor.optimize_candidates(
            puzzle,
            (first, second),
            schedule_beam_width=4,
            schedule_layer_state_limit=32,
        )

        self.assertLessEqual(len(compacted), min(len(first), len(second)))
        self.assertEqual(
            simulate(puzzle, compacted).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_value_dag_compactor_rejects_invalid_candidate_graph_inputs(self) -> None:
        puzzle = Puzzle("invalid-candidate-graph", (2,), (4,), 10)
        valid = [Instruction("*", 0, 0, 1)]
        invalid = [Instruction("+", 0, 1, 2)]

        with self.assertRaisesRegex(ValueError, "undefined"):
            ValueDagCompactor.optimize_candidates(puzzle, (valid, invalid))

    def test_value_dag_compactor_milp_preserves_validity_and_incumbent(self) -> None:
        puzzle = Puzzle("milp-candidate-graph", (2, 3, 10), (7, 70), 100)
        first = [
            Instruction("+", 0, 1, 3),
            Instruction("+", 3, 0, 4),
            Instruction("-", 2, 1, 5),
            Instruction("*", 4, 2, 6),
        ]
        second = [
            Instruction("-", 2, 1, 3),
            Instruction("*", 3, 2, 4),
        ]

        compacted = ValueDagCompactor.optimize_candidates(
            puzzle, (first, second), producer_strategy="milp", milp_time_limit=2.0
        )

        self.assertLessEqual(len(compacted), len(second))
        self.assertEqual(
            simulate(puzzle, compacted).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_value_dag_compactor_rejects_invalid_milp_options(self) -> None:
        puzzle = Puzzle("milp-options", (2,), (4,), 10)
        program = [Instruction("*", 0, 0, 1)]

        with self.assertRaisesRegex(ValueError, "producer_strategy"):
            ValueDagCompactor.optimize_candidates(
                puzzle, (program,), producer_strategy="unknown"
            )
        with self.assertRaisesRegex(ValueError, "time limit"):
            ValueDagCompactor.optimize_candidates(
                puzzle, (program,), milp_time_limit=float("nan")
            )

    def test_value_dag_compactor_discovers_an_unobserved_target_recipe(self) -> None:
        puzzle = Puzzle("new-target-recipe", (2, 5), (8, 10, 18), 100)
        program = [
            Instruction("+", 0, 0, 2),
            Instruction("*", 2, 0, 3),
            Instruction("*", 1, 0, 4),
            Instruction("+", 3, 4, 5),
        ]

        compacted = ValueDagCompactor.optimize(puzzle, program)

        self.assertEqual(len(compacted), 3)
        self.assertEqual(
            simulate(puzzle, compacted).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_value_dag_compactor_can_build_a_target_complement_in_two_steps(self) -> None:
        puzzle = Puzzle("two-step-target-recipe", (2, 5), (24,), 100)
        program = [
            Instruction("*", 1, 0, 2),
            Instruction("*", 2, 0, 3),
            Instruction("+", 0, 0, 4),
            Instruction("+", 3, 4, 5),
        ]

        compacted = ValueDagCompactor.optimize(
            puzzle,
            program,
            search_two_step_target_recipes=True,
        )

        self.assertEqual(len(compacted), 3)
        self.assertEqual(simulate(puzzle, compacted).covered_targets, frozenset({24}))

    def test_value_dag_compactor_bounds_two_step_anchor_search(self) -> None:
        puzzle = Puzzle("two-step-bounded-anchors", (2, 5), (24,), 100)
        program = [
            Instruction("*", 1, 0, 2),
            Instruction("*", 2, 0, 3),
            Instruction("+", 0, 0, 4),
            Instruction("+", 3, 4, 5),
        ]

        compacted = ValueDagCompactor.optimize(
            puzzle,
            program,
            search_two_step_target_recipes=True,
            two_step_anchor_limit=1,
        )

        self.assertEqual(simulate(puzzle, compacted).covered_targets, frozenset({24}))

    def test_value_dag_compactor_requires_a_boolean_two_step_flag(self) -> None:
        puzzle = Puzzle("two-step-flag-type", (2, 5), (24,), 100)
        program = [
            Instruction("*", 1, 0, 2),
            Instruction("*", 2, 0, 3),
            Instruction("+", 0, 0, 4),
            Instruction("+", 3, 4, 5),
        ]

        with self.assertRaisesRegex(ValueError, "boolean"):
            ValueDagCompactor.optimize(
                puzzle,
                program,
                search_two_step_target_recipes=1,
            )

    def test_value_dag_compactor_requires_a_positive_two_step_anchor_limit(self) -> None:
        puzzle = Puzzle("two-step-anchor-limit", (2, 5), (24,), 100)
        program = [
            Instruction("*", 1, 0, 2),
            Instruction("*", 2, 0, 3),
            Instruction("+", 0, 0, 4),
            Instruction("+", 3, 4, 5),
        ]

        with self.assertRaisesRegex(ValueError, "positive integer"):
            ValueDagCompactor.optimize(
                puzzle,
                program,
                search_two_step_target_recipes=True,
                two_step_anchor_limit=0,
            )

    def test_dead_code_elimination_removes_unused_instructions(self) -> None:
        puzzle = Puzzle("dead-code", (1, 2), (3,), 9)
        program = [
            Instruction("+", 0, 0, 2),
            Instruction("+", 1, 1, 3),
            Instruction("+", 0, 1, 4),
            Instruction("*", 4, 4, 5),
        ]

        optimized = DeadCodeEliminator.optimize(puzzle, program)

        self.assertEqual(optimized, [program[2]])
        self.assertEqual(simulate(puzzle, optimized).covered_targets, frozenset({3}))

    def test_dead_code_elimination_preserves_target_dependencies(self) -> None:
        puzzle = Puzzle("target-dependencies", (1,), (3, 6), 10)
        program = [
            Instruction("+", 0, 0, 1),
            Instruction("+", 1, 0, 2),
            Instruction("*", 1, 2, 3),
        ]

        optimized = DeadCodeEliminator.optimize(puzzle, program)

        self.assertEqual(optimized, program)
        self.assertEqual(simulate(puzzle, optimized).covered_targets, frozenset({3, 6}))

    def test_greedy_target_cones_choose_a_shorter_later_producer(self) -> None:
        puzzle = Puzzle("shared-target-cones", (3,), (5, 20, 100), 100)
        program = [
            Instruction("/", 0, 0, 1),
            Instruction("+", 0, 1, 2),
            Instruction("*", 2, 2, 3),
            Instruction("*", 3, 2, 4),
            Instruction("+", 4, 3, 5),
            Instruction("+", 5, 3, 6),
            Instruction("+", 6, 2, 7),
            Instruction("+", 3, 2, 8),
            Instruction("+", 2, 1, 9),
            Instruction("*", 8, 9, 10),
        ]

        first_producer = DeadCodeEliminator.optimize(puzzle, program)
        shared_cones = DeadCodeEliminator.optimize(
            puzzle,
            program,
            strategy="greedy-cone",
        )

        self.assertEqual(len(first_producer), 9)
        self.assertEqual(len(shared_cones), 6)
        self.assertEqual(
            simulate(puzzle, shared_cones).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_seeded_solver_falls_back_when_validation_fails(self) -> None:
        puzzle = Puzzle("seeded-fallback", (1,), (2, 3), 10)
        original_simulate = simulate
        calls = 0

        def fail_first_validation(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise ProgramError("injected validation failure")
            return original_simulate(*args, **kwargs)

        with patch(
            "santa_elf.solver.simulate",
            side_effect=fail_first_validation,
        ):
            program = BinaryConstructionSolver().solve(
                puzzle,
                use_shallow=True,
                seed_limit=4,
            )

        self.assertEqual(original_simulate(puzzle, program).covered_targets, frozenset({2, 3}))

    def test_persistent_expression_closure_keeps_factorized_target_compact(self) -> None:
        puzzle = Puzzle("persistent-expression-closure", (2,), (98_304,), 10**12)
        baseline = BinaryConstructionSolver(
            persistent_expression_cost=1,
            preserve_future_values=True,
        ).solve(
            puzzle,
            target_order=puzzle.targets,
            use_shallow=True,
            seed_limit=8,
            shared_factor_limit=2,
            dynamic_order=True,
        )
        expanded = BinaryConstructionSolver(
            persistent_expression_cost=2,
            preserve_future_values=True,
        ).solve(
            puzzle,
            target_order=puzzle.targets,
            use_shallow=True,
            seed_limit=8,
            shared_factor_limit=2,
            dynamic_order=True,
        )

        self.assertEqual(
            simulate(puzzle, expanded).covered_targets,
            frozenset(puzzle.targets),
        )
        self.assertLessEqual(len(expanded), len(baseline))

    def test_factor_pair_search_finds_large_prime_divisors(self) -> None:
        solver = BinaryConstructionSolver()
        solver._factorization_cache = {}
        target = 1_009 * 1_013

        self.assertIn((1_009, 1_013), solver._factor_pairs(target))

    def test_factor_pair_search_returns_only_exact_divisors(self) -> None:
        solver = BinaryConstructionSolver()
        solver._factorization_cache = {}

        for target in (12, 2**12 * 101, 1_009 * 1_013, 999_940_663_716_834_356):
            with self.subTest(target=target):
                self.assertTrue(
                    all(target % factor == 0 for factor, _ in solver._factor_pairs(target))
                )

    def test_factor_pair_search_limit_exposes_more_balanced_divisors(self) -> None:
        target = 2**7 * 3**3 * 5**2 * 7**2 * 11 * 13
        narrow = BinaryConstructionSolver(factor_divisor_limit=128)
        wide = BinaryConstructionSolver(factor_divisor_limit=512)
        narrow._factorization_cache = {}
        wide._factorization_cache = {}

        narrow_pairs = narrow._factor_pairs(target, max_divisors=narrow._factor_divisor_limit)
        wide_pairs = wide._factor_pairs(target, max_divisors=wide._factor_divisor_limit)

        self.assertEqual(len(narrow_pairs), 128)
        self.assertEqual(len(wide_pairs), 512)
        self.assertTrue(all(target % factor == 0 for factor, _ in wide_pairs))
        self.assertGreater(wide_pairs[-1][0], narrow_pairs[-1][0])

    def test_start_expression_factor_shortens_a_large_target(self) -> None:
        puzzle = Puzzle(
            "start-expression-factor",
            (487, 947, 1513, 1965, 1998),
            (4_554_953_086_937_879,),
            10**18,
        )
        baseline = BinaryConstructionSolver(
            persistent_expression_cost=2,
            preserve_future_values=True,
        ).solve(
            puzzle,
            use_shallow=True,
            seed_limit=8,
            shared_factor_limit=2,
            dynamic_order=True,
        )
        factored = BinaryConstructionSolver(
            persistent_expression_cost=2,
            expression_factor_search=True,
            preserve_future_values=True,
        ).solve(
            puzzle,
            use_shallow=True,
            seed_limit=8,
            shared_factor_limit=2,
            dynamic_order=True,
        )

        self.assertEqual(
            simulate(puzzle, factored).covered_targets,
            frozenset(puzzle.targets),
        )
        self.assertLess(len(factored), len(baseline))

    def test_authorial_solver_rejects_nonpositive_persistent_expression_cost(self) -> None:
        with self.assertRaises(ValueError):
            AuthorialSynthesisSolver(persistent_expression_cost=0)

    def test_authorial_solver_requires_boolean_expression_factor_search(self) -> None:
        with self.assertRaises(ValueError):
            AuthorialSynthesisSolver(expression_factor_search=1)

    def test_register_allocator_preserves_values_used_by_future_encodings(self) -> None:
        solver = BinaryConstructionSolver(preserve_future_values=True)
        solver._registers = list(range(2, 50))
        solver._last_used = list(range(48))
        solver._clock = 100
        solver._instructions = []
        solver._one_index = None
        solver._persistent_values = set()
        solver._reserved_values = set()
        solver._future_use_counts = {4: 1}

        destination = solver._write("+", 0, 1, 100)

        self.assertEqual(destination, 3)
        self.assertEqual(solver._registers[2], 4)
        self.assertEqual(solver._registers[3], 100)

    def test_dynamic_target_order_builds_the_lowest_marginal_cost_first(self) -> None:
        puzzle = Puzzle("dynamic-target-order", (2,), (3, 1024), 1024)
        program = BinaryConstructionSolver(preserve_future_values=True).solve(
            puzzle,
            target_order=(1024, 3),
            use_shallow=True,
            dynamic_order=True,
        )

        registers: list[int | None] = list(puzzle.starting_values) + [None] * 47
        covered_in_order = []
        for instruction in program:
            left = registers[instruction.source_a]
            right = registers[instruction.source_b]
            if instruction.operator == "+":
                value = left + right
            elif instruction.operator == "-":
                value = left - right
            elif instruction.operator == "*":
                value = left * right
            else:
                value = left // right
            registers[instruction.destination] = value
            if value in puzzle.targets and value not in covered_in_order:
                covered_in_order.append(value)

        self.assertEqual(covered_in_order, [3, 1024])
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset(puzzle.targets))

    def test_factorized_construction_covers_large_product(self) -> None:
        target = (2**20 - 1) * (2**17 - 1)
        puzzle = Puzzle("factorized-target", (3, 7), (target,), target)
        program = BinaryConstructionSolver().solve(puzzle)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({target}))

    def test_windowed_signed_binary_digits_reconstruct_values(self) -> None:
        for width in range(3, 15):
            max_digit = 1 << (width - 1)
            for value in range(1, 2049):
                digits = _windowed_signed_binary_digits(value, width)
                reconstructed = sum(
                    digit << (len(digits) - index - 1)
                    for index, digit in enumerate(digits)
                )
                with self.subTest(width=width, value=value):
                    self.assertEqual(reconstructed, value)
                    self.assertTrue(all(
                        digit == 0 or abs(digit) < max_digit and abs(digit) % 2 == 1
                        for digit in digits
                    ))
                    self.assertTrue(all(
                        not (left and right)
                        for left, right in zip(digits, digits[1:])
                    ))

    def test_binary_solver_covers_targets_with_valid_instructions(self) -> None:
        cases = [
            Puzzle("small", (3,), (1, 2, 5, 8), 8),
            Puzzle("large", (7, 11), (1, 17, 255, 1024, 99999), 100000),
            Puzzle("one", (19,), (1,), 19),
            Puzzle("many_initial", tuple(range(1, 49)), (1, 7, 48), 48),
        ]
        solver = BinaryConstructionSolver()
        for puzzle in cases:
            with self.subTest(puzzle=puzzle.puzzle_id):
                program = solver.solve(puzzle)
                result = simulate(puzzle, program)
                self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_solver_is_deterministic(self) -> None:
        puzzle = Puzzle("stable", (5,), (9, 27, 1000), 1000)
        solver = BinaryConstructionSolver()
        self.assertEqual(solver.solve(puzzle), solver.solve(puzzle))

    def test_dynamic_reuse_credit_rewards_targets_that_unlock_other_targets(
        self,
    ) -> None:
        solver = BinaryConstructionSolver()
        solver._registers = [2, 3] + [None] * 46
        solver._value_limit = 100

        credits = solver._dynamic_reuse_credits(
            [5, 7, 8],
            {5: 4, 7: 9, 8: 2},
        )

        self.assertEqual(credits[5], 5)

    def test_dynamic_reuse_weight_preserves_valid_target_coverage(self) -> None:
        puzzle = Puzzle("dynamic-reuse", (2, 3), (7, 8, 13, 17), 100)
        solver = BinaryConstructionSolver()

        program = solver.solve(
            puzzle,
            dynamic_order=True,
            dynamic_reuse_weight=1.0,
        )

        self.assertEqual(
            simulate(puzzle, program).covered_targets,
            frozenset(puzzle.targets),
        )
        self.assertEqual(
            program,
            solver.solve(puzzle, dynamic_order=True, dynamic_reuse_weight=1.0),
        )

    def test_dynamic_reuse_weight_must_be_finite_and_nonnegative(self) -> None:
        puzzle = Puzzle("invalid-reuse-weight", (2,), (3,), 3)
        for weight in (-1, float("inf"), float("nan"), True, 10**1000):
            with self.subTest(weight=weight):
                with self.assertRaises(ValueError):
                    BinaryConstructionSolver().solve(
                        puzzle,
                        dynamic_order=True,
                        dynamic_reuse_weight=weight,
                    )

        with self.assertRaisesRegex(ValueError, "requires dynamic_order"):
            BinaryConstructionSolver().solve(
                puzzle,
                dynamic_reuse_weight=1.0,
            )

    def test_solver_uses_existing_factors_for_large_targets(self) -> None:
        factor = 1_000_000_007
        target = 17 * factor
        puzzle = Puzzle("factored", (factor,), (target,), target)
        program = BinaryConstructionSolver().solve(puzzle)
        self.assertLessEqual(len(program), 7)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({target}))

    def test_solver_discovers_shallow_products_of_multiple_starts(self) -> None:
        puzzle = Puzzle("shallow-product", (2, 3, 5), (30,), 30)
        program = BinaryConstructionSolver().solve(puzzle, use_shallow=True)
        self.assertEqual(len(program), 2)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({30}))

    def test_reverse_search_finds_a_short_multiplication_chain(self) -> None:
        puzzle = Puzzle("reverse-chain", (2, 3), (162,), 162)
        program = BinaryConstructionSolver().solve(puzzle, use_shallow=True)
        self.assertLessEqual(len(program), 4)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({162}))

    def test_reverse_expression_anchors_produce_a_valid_program(self) -> None:
        puzzle = Puzzle("reverse-expression-anchors", (3, 5, 12), (243, 360, 625), 10_000)
        solver = BinaryConstructionSolver(
            reverse_depth=3,
            reverse_beam_width=32,
            persistent_expression_cost=2,
            include_reverse_expression_anchors=True,
        )
        program = solver.solve(puzzle, use_shallow=True, seed_limit=8)
        self.assertEqual(
            simulate(puzzle, program).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_reverse_anchor_limit_must_be_positive(self) -> None:
        with self.assertRaisesRegex(ValueError, "Search limits"):
            BinaryConstructionSolver(reverse_anchor_limit=0)

    def test_reverse_expression_anchor_flag_must_be_boolean(self) -> None:
        with self.assertRaisesRegex(ValueError, "feature flags"):
            BinaryConstructionSolver(include_reverse_expression_anchors=1)

    def test_shared_expression_factor_seeds_a_reusable_start_expression(self) -> None:
        puzzle = Puzzle(
            "shared-expression-factor",
            (3, 5),
            (1_280, 1_920, 3_200),
            5_000,
        )
        baseline = BinaryConstructionSolver(
            initial_expression_cost=2,
            persistent_expression_cost=2,
            include_starting_value_radices=False,
        ).solve(puzzle, use_shallow=True)
        program = BinaryConstructionSolver(
            initial_expression_cost=2,
            persistent_expression_cost=2,
            include_starting_value_radices=False,
        ).solve(
            puzzle,
            use_shallow=True,
            shared_expression_factor_limit=1,
        )
        self.assertEqual(
            simulate(puzzle, program).covered_targets,
            frozenset(puzzle.targets),
        )
        self.assertLess(len(program), len(baseline))

    def test_shared_expression_factor_limit_requires_shallow_search(self) -> None:
        puzzle = Puzzle("expression-factor-option", (3, 5), (8,), 100)
        with self.assertRaisesRegex(ValueError, "require shallow"):
            BinaryConstructionSolver().solve(
                puzzle,
                shared_expression_factor_limit=1,
            )

    def test_expression_factor_search_uses_offsets_from_start_expressions(self) -> None:
        for target in (87, 93):
            with self.subTest(target=target):
                puzzle = Puzzle("expression-factor-offset", (3, 5), (target,), 200)
                baseline = BinaryConstructionSolver(
                    reverse_depth=1,
                    reverse_beam_width=4,
                    initial_expression_cost=2,
                    persistent_expression_cost=2,
                    expression_factor_search=True,
                    include_starting_value_radices=False,
                ).solve(puzzle, use_shallow=True)
                with_offsets = BinaryConstructionSolver(
                    reverse_depth=1,
                    reverse_beam_width=4,
                    initial_expression_cost=2,
                    persistent_expression_cost=2,
                    expression_factor_search=True,
                    expression_factor_offsets=True,
                    include_starting_value_radices=False,
                ).solve(puzzle, use_shallow=True)
                self.assertEqual(
                    simulate(puzzle, with_offsets).covered_targets,
                    frozenset({target}),
                )
                self.assertLess(len(with_offsets), len(baseline))

    def test_expression_factor_offsets_require_factor_search(self) -> None:
        with self.assertRaisesRegex(ValueError, "require expression factor search"):
            BinaryConstructionSolver(expression_factor_offsets=True)

    def test_expression_factors_can_use_generated_offset_expressions(self) -> None:
        starting_values = (1_997, 1_998, 2_011)
        factor = starting_values[0] * starting_values[1]
        offset = starting_values[0] + starting_values[2]
        quotient = (1 << 37) + 12_345
        puzzle = Puzzle(
            "expression-valued-factor-offset",
            starting_values,
            (factor * quotient - offset, factor * quotient + offset),
            10**18,
        )
        options = {
            "reverse_depth": 1,
            "reverse_beam_width": 4,
            "initial_expression_cost": 2,
            "persistent_expression_cost": 2,
            "expression_factor_search": True,
            "expression_factor_offsets": True,
            "include_starting_value_radices": False,
        }
        baseline = BinaryConstructionSolver(**options).solve(
            puzzle,
            use_shallow=True,
        )
        improved = BinaryConstructionSolver(
            **options,
            expression_factor_expression_offsets=True,
        ).solve(puzzle, use_shallow=True)
        self.assertEqual(
            simulate(puzzle, improved).covered_targets,
            frozenset(puzzle.targets),
        )
        self.assertLess(len(improved), len(baseline))

    def test_expression_valued_offsets_require_factor_search_and_shallow_mode(self) -> None:
        with self.assertRaisesRegex(ValueError, "require expression factor search"):
            BinaryConstructionSolver(expression_factor_expression_offsets=True)
        puzzle = Puzzle("expression-offset-option", (3, 5), (8,), 100)
        with self.assertRaisesRegex(ValueError, "require shallow expressions"):
            BinaryConstructionSolver(
                expression_factor_search=True,
                expression_factor_expression_offsets=True,
            ).solve(puzzle)


    def test_seeded_constant_basis_covers_targets_and_preserves_registers(self) -> None:
        puzzle = Puzzle("seeded-basis", (7,), (35, 49, 77), 100)
        program = BinaryConstructionSolver().solve(
            puzzle,
            use_shallow=True,
            seed_limit=12,
        )
        self.assertEqual(
            simulate(puzzle, program).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_authorial_solver_caps_seed_basis_at_value_limit(self) -> None:
        puzzle = Puzzle("small-value-limit", (2, 3), (4, 6, 7), 7)
        program = AuthorialSynthesisSolver().solve(puzzle)
        self.assertEqual(
            simulate(puzzle, program).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_authorial_solver_rejects_negative_constant_basis_limit(self) -> None:
        with self.assertRaisesRegex(ValueError, "basis limit"):
            AuthorialSynthesisSolver(constant_basis_limit=-1)

    def test_authorial_solver_keeps_the_shorter_complete_search_pass(self) -> None:
        puzzle = Puzzle("strategy-selection", (2, 3, 5), (30,), 30)
        baseline = BinaryConstructionSolver().solve(puzzle)
        with patch.object(
            DeadCodeEliminator,
            "optimize",
            wraps=DeadCodeEliminator.optimize,
        ) as optimize:
            selected = AuthorialSynthesisSolver().solve(puzzle)
        self.assertLessEqual(len(selected), len(baseline))
        self.assertEqual(simulate(puzzle, selected).covered_targets, frozenset({30}))
        self.assertEqual(optimize.call_args.kwargs["strategy"], "greedy-cone")

    def test_authorial_solver_compares_seed_basis_sizes(self) -> None:
        puzzle = Puzzle("basis-selection", (3, 7), (35, 77, 105), 200)
        selected = AuthorialSynthesisSolver(constant_basis_limit=32).solve(puzzle)
        for seed_limit in (16, 32):
            candidate = BinaryConstructionSolver(
                reverse_depth=2,
                reverse_beam_width=16,
            ).solve(puzzle, use_shallow=True, seed_limit=seed_limit)
            self.assertLessEqual(len(selected), len(candidate))
        self.assertEqual(
            simulate(puzzle, selected).covered_targets,
            frozenset(puzzle.targets),
        )

    def test_authorial_solver_uses_easy_first_schedule_for_seeded_passes(self) -> None:
        puzzle = Puzzle("easy-first", (3,), (31, 32, 33, 1024), 1024)
        observed_orders = []
        dynamic_modes = []
        dynamic_seed_limits = []
        original_solve = BinaryConstructionSolver.solve

        def capture_order(solver, current_puzzle, *args, **kwargs):
            order = kwargs.get("target_order")
            if order is not None:
                observed_orders.append(order)
            dynamic = kwargs.get("dynamic_order", False)
            dynamic_modes.append(dynamic)
            if dynamic:
                dynamic_seed_limits.append(kwargs.get("seed_limit"))
            return original_solve(solver, current_puzzle, *args, **kwargs)

        with patch.object(BinaryConstructionSolver, "solve", capture_order):
            program = AuthorialSynthesisSolver().solve(puzzle)

        expected_order = _easy_first_target_order(puzzle.targets)
        self.assertEqual(expected_order, (32, 31, 33, 1024))
        self.assertTrue(observed_orders)
        self.assertTrue(all(order == expected_order for order in observed_orders))
        self.assertIn(True, dynamic_modes)
        self.assertIn(8, dynamic_seed_limits)
        self.assertIn(16, dynamic_seed_limits)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset(puzzle.targets))

    def test_signed_binary_representation_shortens_long_runs_of_ones(self) -> None:
        target = (1 << 40) - 1
        puzzle = Puzzle("signed-binary", (37,), (target,), 1 << 40)
        program = BinaryConstructionSolver().solve(puzzle)
        self.assertLessEqual(len(program), 32)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({target}))

    def test_radix_encoding_uses_a_shared_small_integer_basis(self) -> None:
        puzzle = Puzzle("radix-encoding", (37,), (123456789012345678,), 999999999999999999)
        program = BinaryConstructionSolver().solve(puzzle)
        result = simulate(puzzle, program)
        self.assertEqual(result.covered_targets, frozenset(puzzle.targets))
        self.assertLessEqual(len(program), 39)

    def test_starting_values_can_be_used_as_positional_radix_bases(self) -> None:
        base = 487
        target = base**6 + base**3 + 1
        puzzle = Puzzle("starting-value-radix", (base,), (target,), 10**18)
        baseline = BinaryConstructionSolver(
            include_starting_value_radices=False
        ).solve(puzzle)
        expanded_solver = BinaryConstructionSolver()
        expanded = expanded_solver.solve(puzzle)

        self.assertIn("radix487", expanded_solver._integer_encodings)
        self.assertLess(len(expanded), len(baseline))
        self.assertEqual(simulate(puzzle, expanded).covered_targets, frozenset({target}))

    def test_radix_encoding_respects_a_full_register_file(self) -> None:
        puzzle = Puzzle(
            "radix-full-register-file",
            tuple(range(1, 49)),
            (123456789012345678,),
            999999999999999999,
        )
        program = BinaryConstructionSolver().solve(puzzle)
        result = simulate(puzzle, program)
        self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_balanced_radix_digits_reconstruct_positive_integers(self) -> None:
        for base in (4, 8, 16, 32, 64, 128):
            for value in range(1, 2049):
                digits = BinaryConstructionSolver._radix_digits(
                    value, base, signed=True
                )
                reconstructed = sum(
                    digit * base ** (len(digits) - index - 1)
                    for index, digit in enumerate(digits)
                )
                with self.subTest(base=base, value=value):
                    self.assertEqual(reconstructed, value)
                    self.assertTrue(all(abs(digit) <= base // 2 for digit in digits))

    def test_balanced_radix_program_uses_exact_subtractions(self) -> None:
        puzzle = Puzzle(
            "balanced-radix", (37,), (999999999999999999,), 10**18
        )
        solver = BinaryConstructionSolver()
        solver._registers = list(puzzle.starting_values) + [None] * 47
        solver._last_used = [0] * 48
        solver._clock = 1
        solver._instructions = []
        solver._reserved_values = set()
        solver._persistent_values = set()
        solver._value_limit = puzzle.value_limit
        solver._encoding_cost_cache = {}
        solver._one_index = None
        result_index = solver._ensure_binary(puzzle.targets[0], "sradix128")
        self.assertGreaterEqual(result_index, 0)
        self.assertIn("-", [instruction.operator for instruction in solver._instructions])
        result = simulate(puzzle, solver._instructions)
        self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_radix_basis_pressure_preserves_selected_factor(self) -> None:
        puzzle = Puzzle(
            "radix-basis-pressure",
            (830, 1904),
            (
                108176285799474717, 184214268681527056, 217247938914566294,
                226327842261037006, 254112231700580560, 290256004238004588,
                342140153177356792, 357488192127062212, 364792805384386103,
                470110201235053451, 487514943650889516, 498525623348411127,
                516589658757675194, 519611922740060576, 530343383693386980,
                585261126488071592, 699341584341353069, 713666845060745672,
                743870549039372527, 753435644193058422, 758823548023326740,
                767083107822340739, 802083780001388001, 810404825638964813,
                832495138844609758, 833657535167426546, 862397118918956028,
                877669081474530292, 907005435568078160, 935031812633797847,
                979198807011467977,
            ),
            996748373795789063,
        )
        program = BinaryConstructionSolver(
            reverse_depth=1,
            reverse_beam_width=4,
        ).solve(puzzle)
        result = simulate(puzzle, program)
        self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_factorized_program_respects_tight_value_limit(self) -> None:
        target = (1 << 40) - 1
        puzzle = Puzzle("tight-limit", (37,), (target,), target)
        program = BinaryConstructionSolver().solve(puzzle)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({target}))

    def test_solver_uses_a_single_direct_operation_without_building_one(self) -> None:
        puzzle = Puzzle("direct", (123, 321), (444,), 444)
        program = BinaryConstructionSolver().solve(puzzle)
        self.assertEqual(len(program), 1)
        self.assertEqual(simulate(puzzle, program).covered_targets, frozenset({444}))

    def test_solver_handles_many_targets_with_register_reuse(self) -> None:
        targets = tuple(range(1, 129))
        puzzle = Puzzle("dense-targets", (997, 1231), targets, 1231)
        program = BinaryConstructionSolver().solve(puzzle)
        result = simulate(puzzle, program)
        self.assertEqual(result.covered_targets, frozenset(targets))
        self.assertLessEqual(len(program), 4096)

    def test_solver_covers_deterministically_generated_arithmetic_puzzles(self) -> None:
        generator = random.Random(20261209)
        solver = BinaryConstructionSolver()
        for case_number in range(40):
            starting_values = [generator.randint(2, 5000) for _ in range(generator.randint(1, 6))]
            value_limit = generator.randint(100_000, 10**12)
            available = starting_values[:]
            targets: set[int] = set()
            for _ in range(8):
                left = generator.choice(available)
                right = generator.choice(available)
                operation = generator.choice(("+", "-", "*", "/"))
                if operation == "+":
                    result = left + right
                elif operation == "-":
                    if left <= right:
                        continue
                    result = left - right
                elif operation == "*":
                    result = left * right
                else:
                    if left % right:
                        continue
                    result = left // right
                if 0 < result <= value_limit:
                    available.append(result)
                    targets.add(result)

            if not targets:
                targets.add(generator.randint(1, 10_000))
            puzzle = Puzzle(
                f"generated_{case_number:03d}",
                tuple(starting_values),
                tuple(sorted(targets)),
                value_limit,
            )
            with self.subTest(puzzle=puzzle.puzzle_id):
                result = simulate(puzzle, solver.solve(puzzle))
                self.assertEqual(result.covered_targets, frozenset(puzzle.targets))


class DataAndSubmissionTests(unittest.TestCase):
    def test_puzzle_csv_to_submission_round_trip(self) -> None:
        puzzle = Puzzle("scored_0001", (3,), (1, 2, 5, 8), 9)
        program = [Instruction("/", 0, 0, 1), Instruction("-", 0, 1, 2),
                   Instruction("+", 0, 2, 3), Instruction("+", 0, 3, 4)]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            puzzles_path = root / "puzzles.csv"
            with puzzles_path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["id", "starting_values", "targets", "value_limit", "registers"])
                writer.writerow([puzzle.puzzle_id, json.dumps(puzzle.starting_values),
                                 json.dumps(puzzle.targets), puzzle.value_limit, puzzle.registers])
            loaded = load_puzzles(puzzles_path)
            self.assertEqual(loaded, [puzzle])
            submission_path = root / "submission.csv"
            write_submission(submission_path, [(puzzle.puzzle_id, program)])
            results, score = validate_submission(loaded, submission_path)
            self.assertEqual(score, 4)
            self.assertEqual(results[puzzle.puzzle_id].covered_targets, frozenset(puzzle.targets))

    def test_duplicate_submission_ids_are_rejected(self) -> None:
        puzzle = Puzzle("p1", (2,), (2,), 2)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "submission.csv"
            path.write_text('id,program\np1,"[]"\np1,"[]"\n', encoding="utf-8")
            with self.assertRaisesRegex(PuzzleError, "Duplicate"):
                validate_submission([puzzle], path)

    def test_missing_submission_ids_are_rejected(self) -> None:
        puzzles = [Puzzle("p1", (2,), (2,), 2), Puzzle("p2", (3,), (3,), 3)]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "submission.csv"
            path.write_text('id,program\np1,"[]"\n', encoding="utf-8")
            with self.assertRaisesRegex(PuzzleError, "missing"):
                validate_submission(puzzles, path)

    def test_instruction_shape_and_register_indices_are_validated(self) -> None:
        with self.assertRaises(PuzzleError):
            Instruction.from_json_value(["+", 0, 1])
        with self.assertRaises(PuzzleError):
            Instruction("+", 0, 48, 1)
        with self.assertRaises(PuzzleError):
            Instruction.from_json_value([[], 0, 1, 2])

    def test_instruction_limit_is_enforced(self) -> None:
        puzzle = Puzzle("instruction-limit", (1,), (1,), 1)
        program = [Instruction("/", 0, 0, 0)] * 4097
        with self.assertRaisesRegex(ProgramError, "4096"):
            simulate(puzzle, program)

    def test_program_cell_byte_limit_is_enforced(self) -> None:
        puzzle = Puzzle("byte-limit", (1,), (1,), 1)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "submission.csv"
            oversized_cell = "[" + (" " * 131072) + "]"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["id", "program"])
                writer.writerow([puzzle.puzzle_id, oversized_cell])
            with self.assertRaisesRegex(PuzzleError, "byte limit"):
                validate_submission([puzzle], path)

    def test_portfolio_merge_selects_shortest_valid_program(self) -> None:
        puzzles = [Puzzle("p1", (2,), (4,), 4)]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            portfolio = root / "portfolio.csv"
            with portfolio.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["id", "instructions", "source", "program"])
                writer.writerow(["p1", 2, "test", json.dumps([["+", 0, 0, 1], ["+", 0, 0, 2]], separators=(",", ":"))])
                writer.writerow(["p1", 1, "test", json.dumps([["+", 0, 0, 2]], separators=(",", ":"))])
                writer.writerow(["unknown", 0, "test", "[]"])
            output = root / "merged.csv"
            score, external_count = merge_candidate_portfolios(
                puzzles, [portfolio], output
            )
            self.assertEqual((score, external_count), (1, 1))
            results, validated_score = validate_submission(puzzles, output)
            self.assertEqual(validated_score, 1)
            self.assertEqual(results["p1"].covered_targets, frozenset({4}))

    def test_portfolio_merge_rejects_uncovered_puzzles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            portfolio = root / "portfolio.csv"
            portfolio.write_text("id,program\np1,[]\n", encoding="utf-8")
            with self.assertRaisesRegex(PuzzleError, "No valid program"):
                merge_candidate_portfolios(
                    [Puzzle("p1", (2,), (3,), 3)], [portfolio], root / "out.csv"
                )

    def test_boolean_is_not_accepted_as_integer(self) -> None:
        with self.assertRaises(PuzzleError):
            Puzzle("bool", (True,), (1,), 1)


if __name__ == "__main__":
    unittest.main()
