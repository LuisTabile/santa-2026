"""Semantics-preserving optimizations for generated register programs."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite

from .models import Instruction, Puzzle
from .simulator import ProgramError, simulate


@dataclass(frozen=True, slots=True)
class _ValueNode:
    """One unique value in an expression DAG extracted from a valid program."""

    value: int
    operator: str | None = None
    left: int | None = None
    right: int | None = None


@dataclass(frozen=True, slots=True)
class _ValueProducer:
    """One locally observed operation that produces a value node."""

    operator: str
    left: int
    right: int


class ValueDagCompactor:
    """Rebuild a program after sharing values and lowering register pressure."""

    @staticmethod
    def optimize(
        puzzle: Puzzle,
        program: Iterable[Instruction],
        *,
        search_two_step_target_recipes: bool = False,
        two_step_anchor_limit: int = 256,
        producer_search_limit: int = 4,
    ) -> list[Instruction]:
        """Deduplicate equal values, retain target ancestors, and reallocate registers.

        The input program supplies candidate arithmetic expressions only. The
        first observed producer anchors each value, and later observed producers
        are tested as local rewrites. The result is deterministic and independent
        of external solution portfolios. If no shorter replay-valid graph can be
        allocated, the original program is returned.
        """
        instructions = tuple(program)
        if not isinstance(search_two_step_target_recipes, bool):
            raise ValueError("Target-recipe search flag must be boolean")
        if (
            isinstance(two_step_anchor_limit, bool)
            or not isinstance(two_step_anchor_limit, int)
            or two_step_anchor_limit < 1
        ):
            raise ValueError("Two-step anchor limit must be a positive integer")
        if (
            isinstance(producer_search_limit, bool)
            or not isinstance(producer_search_limit, int)
            or producer_search_limit < 1
        ):
            raise ValueError("Producer search limit must be a positive integer")
        original_result = simulate(puzzle, instructions)
        nodes: list[_ValueNode] = []
        value_to_node: dict[int, int] = {}
        producers: dict[int, list[_ValueProducer]] = {}
        register_nodes: list[int] = []
        for register, value in enumerate(puzzle.starting_values):
            node_id = value_to_node.get(value)
            if node_id is None:
                node_id = len(nodes)
                nodes.append(_ValueNode(value))
                value_to_node[value] = node_id
            register_nodes.append(node_id)
        register_nodes.extend([-1] * (puzzle.registers - len(register_nodes)))
        register_values = list(puzzle.starting_values) + [None] * (
            puzzle.registers - len(puzzle.starting_values)
        )

        for instruction in instructions:
            left_value = register_values[instruction.source_a]
            right_value = register_values[instruction.source_b]
            if left_value is None or right_value is None:
                raise AssertionError("Validated program unexpectedly reads an empty register")
            if instruction.operator == "+":
                value = left_value + right_value
            elif instruction.operator == "-":
                value = left_value - right_value
            elif instruction.operator == "*":
                value = left_value * right_value
            else:
                value = left_value // right_value

            node_id = value_to_node.get(value)
            if node_id is None:
                node_id = len(nodes)
                producer = _ValueProducer(
                    instruction.operator,
                    register_nodes[instruction.source_a],
                    register_nodes[instruction.source_b],
                )
                nodes.append(
                    _ValueNode(
                        value,
                        producer.operator,
                        producer.left,
                        producer.right,
                    )
                )
                value_to_node[value] = node_id
                producers[node_id] = [producer]
            elif nodes[node_id].operator is not None:
                producer = _ValueProducer(
                    instruction.operator,
                    register_nodes[instruction.source_a],
                    register_nodes[instruction.source_b],
                )
                options = producers[node_id]
                if producer not in options:
                    options.append(producer)
            register_nodes[instruction.destination] = node_id
            register_values[instruction.destination] = value

        return ValueDagCompactor._optimize_candidate_graph(
            puzzle,
            nodes,
            value_to_node,
            producers,
            list(instructions),
            original_result,
            search_two_step_target_recipes,
            two_step_anchor_limit,
            producer_search_limit,
        )

    @staticmethod
    def optimize_candidates(
        puzzle: Puzzle,
        candidate_programs: Iterable[Iterable[Instruction]],
        *,
        search_two_step_target_recipes: bool = False,
        search_internal_rewrites: bool = False,
        search_distributive_factoring: bool = False,
        distributive_factor_limit: int = 64,
        distributive_helper_limit: int = 32,
        distributive_pair_limit: int = 10_000,
        internal_anchor_limit: int = 128,
        internal_producer_limit: int = 8,
        two_step_anchor_limit: int = 256,
        producer_search_limit: int = 4,
        producer_strategy: str = "greedy",
        milp_time_limit: float = 10.0,
        schedule_beam_width: int = 0,
        schedule_layer_state_limit: int = 256,
    ) -> list[Instruction]:
        """Compact a union of exact-replay-valid, locally generated candidates.

        The method combines value producers from independent authorial solver
        runs, then compiles and replays the selected target graph. Candidate
        programs are search inputs only; the returned program is synthesized
        from the union graph and does not copy any row from an external source.
        """
        if not isinstance(search_two_step_target_recipes, bool):
            raise ValueError("Target-recipe search flag must be boolean")
        if not isinstance(search_internal_rewrites, bool):
            raise ValueError("Internal-rewrite search flag must be boolean")
        if not isinstance(search_distributive_factoring, bool):
            raise ValueError("Distributive-factoring search flag must be boolean")
        if any(
            isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
            for limit in (
                distributive_factor_limit,
                distributive_helper_limit,
                distributive_pair_limit,
            )
        ):
            raise ValueError("Distributive-factoring search limits must be positive integers")
        if (
            isinstance(two_step_anchor_limit, bool)
            or not isinstance(two_step_anchor_limit, int)
            or two_step_anchor_limit < 1
        ):
            raise ValueError("Two-step anchor limit must be a positive integer")
        if (
            isinstance(producer_search_limit, bool)
            or not isinstance(producer_search_limit, int)
            or producer_search_limit < 1
        ):
            raise ValueError("Producer search limit must be a positive integer")
        if (
            isinstance(internal_anchor_limit, bool)
            or not isinstance(internal_anchor_limit, int)
            or internal_anchor_limit < 1
            or isinstance(internal_producer_limit, bool)
            or not isinstance(internal_producer_limit, int)
            or internal_producer_limit < 1
        ):
            raise ValueError("Internal-rewrite search limits must be positive integers")
        if producer_strategy not in {"greedy", "milp"}:
            raise ValueError("producer_strategy must be 'greedy' or 'milp'")
        if not isfinite(milp_time_limit) or milp_time_limit <= 0:
            raise ValueError("MILP time limit must be finite and positive")
        if (
            isinstance(schedule_beam_width, bool)
            or not isinstance(schedule_beam_width, int)
            or schedule_beam_width < 0
            or isinstance(schedule_layer_state_limit, bool)
            or not isinstance(schedule_layer_state_limit, int)
            or schedule_layer_state_limit < 1
        ):
            raise ValueError(
                "Schedule beam width must be non-negative and layer state limit positive"
            )
        programs = [tuple(program) for program in candidate_programs]
        if not programs:
            raise ValueError("At least one candidate program is required")
        results = [simulate(puzzle, program) for program in programs]
        expected_coverage = results[0].covered_targets
        if any(result.covered_targets != expected_coverage for result in results[1:]):
            raise ValueError("All candidate programs must cover the same target set")
        incumbent_index = min(range(len(programs)), key=lambda index: len(programs[index]))
        incumbent = list(programs[incumbent_index])
        nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
            puzzle, programs
        )
        if search_internal_rewrites:
            ValueDagCompactor._add_internal_rewrites(
                nodes,
                producers,
                {value_to_node[target] for target in puzzle.targets},
                value_to_node,
                puzzle.value_limit,
                anchor_limit=internal_anchor_limit,
                producer_limit=internal_producer_limit,
            )
        if search_distributive_factoring:
            ValueDagCompactor._add_distributive_factor_rewrites(
                nodes,
                producers,
                value_to_node,
                puzzle.value_limit,
                rewrite_limit=distributive_factor_limit,
                helper_limit=distributive_helper_limit,
                pair_limit=distributive_pair_limit,
            )
        if producer_strategy == "milp":
            milp_candidate = ValueDagCompactor._optimize_candidate_graph_milp(
                puzzle,
                nodes,
                value_to_node,
                producers,
                incumbent,
                results[incumbent_index],
                search_two_step_target_recipes,
                milp_time_limit,
                two_step_anchor_limit,
            )
            if len(milp_candidate) < len(incumbent):
                return milp_candidate
        return ValueDagCompactor._optimize_candidate_graph(
            puzzle,
            nodes,
            value_to_node,
            producers,
            incumbent,
            results[incumbent_index],
            search_two_step_target_recipes,
            two_step_anchor_limit,
            producer_search_limit,
            schedule_beam_width,
            schedule_layer_state_limit,
        )

    @staticmethod
    def _optimize_candidate_graph_milp(
        puzzle: Puzzle,
        nodes: list[_ValueNode],
        value_to_node: dict[int, int],
        producers: dict[int, list[_ValueProducer]],
        incumbent: list[Instruction],
        original_result,
        search_two_step_target_recipes: bool,
        time_limit: float,
        two_step_anchor_limit: int = 256,
    ) -> list[Instruction]:
        """Choose a minimum-size acyclic producer graph with a binary MILP."""
        try:
            from scipy.optimize import Bounds, LinearConstraint, milp
            from scipy.sparse import coo_matrix
        except ImportError as error:
            raise RuntimeError(
                "MILP producer selection requires the 'optimization' extra (SciPy)"
            ) from error

        target_nodes = {value_to_node[target] for target in puzzle.targets}
        ValueDagCompactor._add_target_rewrites(
            nodes,
            producers,
            target_nodes,
            value_to_node,
            puzzle.value_limit,
            search_two_step_target_recipes,
            two_step_anchor_limit,
        )
        starting_nodes = {
            node_id for node_id, node in enumerate(nodes) if node.operator is None
        }
        recipe_variables = [
            (node_id, producer_index)
            for node_id in range(len(nodes))
            if node_id not in starting_nodes
            for producer_index, _ in enumerate(producers.get(node_id, ()))
        ]
        node_count = len(nodes)
        recipe_count = len(recipe_variables)
        value_variables = {node_id: node_id for node_id in range(node_count)}
        recipe_offset = node_count
        recipe_variable = {
            pair: recipe_offset + index for index, pair in enumerate(recipe_variables)
        }
        order_offset = node_count + recipe_count
        variable_count = order_offset + node_count
        big_m = node_count + 1

        lower_bounds = [0.0] * variable_count
        upper_bounds = [1.0] * (node_count + recipe_count) + [
            float(node_count)
        ] * node_count
        for node_id in starting_nodes:
            lower_bounds[value_variables[node_id]] = 1.0
            upper_bounds[value_variables[node_id]] = 1.0
            upper_bounds[order_offset + node_id] = 0.0
        for target_node in target_nodes:
            lower_bounds[value_variables[target_node]] = 1.0
            upper_bounds[value_variables[target_node]] = 1.0

        objective = [0.0] * variable_count
        for node_id in range(node_count):
            if node_id not in starting_nodes:
                objective[value_variables[node_id]] = 1.0

        row_indices: list[int] = []
        column_indices: list[int] = []
        coefficients: list[float] = []
        constraint_lower: list[float] = []
        constraint_upper: list[float] = []

        def add_constraint(
            terms: Iterable[tuple[int, float]],
            lower: float = -float("inf"),
            upper: float = float("inf"),
        ) -> None:
            row = len(constraint_lower)
            for column, coefficient in terms:
                row_indices.append(row)
                column_indices.append(column)
                coefficients.append(coefficient)
            constraint_lower.append(lower)
            constraint_upper.append(upper)

        for node_id in range(node_count):
            if node_id in starting_nodes:
                continue
            options = producers.get(node_id, ())
            if not options:
                upper_bounds[value_variables[node_id]] = 0.0
                continue
            add_constraint(
                [
                    *((recipe_variable[node_id, index], 1.0) for index in range(len(options))),
                    (value_variables[node_id], -1.0),
                ],
                lower=0.0,
                upper=0.0,
            )
            for producer_index, producer in enumerate(options):
                recipe_index = recipe_variable[node_id, producer_index]
                for dependency in {producer.left, producer.right}:
                    add_constraint(
                        ((recipe_index, 1.0), (value_variables[dependency], -1.0)),
                        upper=0.0,
                    )
                    add_constraint(
                        (
                            (order_offset + node_id, 1.0),
                            (order_offset + dependency, -1.0),
                            (recipe_index, -float(big_m)),
                        ),
                        lower=1.0 - big_m,
                    )

        constraints = LinearConstraint(
            coo_matrix(
                (coefficients, (row_indices, column_indices)),
                shape=(len(constraint_lower), variable_count),
            ).tocsr(),
            constraint_lower,
            constraint_upper,
        )
        solution = milp(
            objective,
            integrality=[1] * (node_count + recipe_count) + [0] * node_count,
            bounds=Bounds(lower_bounds, upper_bounds),
            constraints=constraints,
            options={"time_limit": time_limit},
        )
        if solution.x is None:
            return incumbent

        selected_nodes = nodes.copy()
        retained = {
            node_id
            for node_id in range(node_count)
            if solution.x[value_variables[node_id]] > 0.5
        }
        for node_id in retained.difference(starting_nodes):
            options = producers.get(node_id, ())
            chosen = next(
                (
                    producer
                    for producer_index, producer in enumerate(options)
                    if solution.x[recipe_variable[node_id, producer_index]] > 0.5
                ),
                None,
            )
            if chosen is None:
                return incumbent
            selected_nodes[node_id] = _ValueNode(
                nodes[node_id].value,
                chosen.operator,
                chosen.left,
                chosen.right,
            )
        topological_order = sorted(
            retained,
            key=lambda node_id: (solution.x[order_offset + node_id], node_id),
        )
        return ValueDagCompactor._compile_best(
            puzzle,
            selected_nodes,
            retained,
            topological_order,
            incumbent,
            original_result,
        )

    @staticmethod
    def _build_candidate_graph(
        puzzle: Puzzle,
        programs: Iterable[Iterable[Instruction]],
    ) -> tuple[list[_ValueNode], dict[int, int], dict[int, list[_ValueProducer]]]:
        """Extract and merge value producers from several valid programs."""
        nodes: list[_ValueNode] = []
        value_to_node: dict[int, int] = {}
        producers: dict[int, list[_ValueProducer]] = {}
        for value in puzzle.starting_values:
            if value not in value_to_node:
                value_to_node[value] = len(nodes)
                nodes.append(_ValueNode(value))
        start_nodes = [value_to_node[value] for value in puzzle.starting_values]

        for program in programs:
            register_nodes = start_nodes + [-1] * (
                puzzle.registers - len(puzzle.starting_values)
            )
            register_values: list[int | None] = list(puzzle.starting_values) + [None] * (
                puzzle.registers - len(puzzle.starting_values)
            )
            for instruction in program:
                left_value = register_values[instruction.source_a]
                right_value = register_values[instruction.source_b]
                if left_value is None or right_value is None:
                    raise AssertionError(
                        "Validated candidate unexpectedly reads an undefined register"
                    )
                if instruction.operator == "+":
                    value = left_value + right_value
                elif instruction.operator == "-":
                    value = left_value - right_value
                elif instruction.operator == "*":
                    value = left_value * right_value
                else:
                    value = left_value // right_value

                producer = _ValueProducer(
                    instruction.operator,
                    register_nodes[instruction.source_a],
                    register_nodes[instruction.source_b],
                )
                node_id = value_to_node.get(value)
                if node_id is None:
                    node_id = len(nodes)
                    nodes.append(
                        _ValueNode(
                            value,
                            producer.operator,
                            producer.left,
                            producer.right,
                        )
                    )
                    value_to_node[value] = node_id
                    producers[node_id] = [producer]
                elif nodes[node_id].operator is not None:
                    options = producers.setdefault(node_id, [])
                    if producer not in options:
                        options.append(producer)
                register_nodes[instruction.destination] = node_id
                register_values[instruction.destination] = value
        return nodes, value_to_node, producers

    @staticmethod
    def _add_internal_rewrites(
        nodes: list[_ValueNode],
        producers: dict[int, list[_ValueProducer]],
        target_nodes: set[int],
        value_to_node: dict[int, int],
        value_limit: int,
        *,
        anchor_limit: int = 128,
        producer_limit: int = 8,
    ) -> None:
        """Add exact one-step alternatives for shared non-target DAG values."""
        depths = [0] * len(nodes)
        fanout: Counter[int] = Counter()
        for node_id, node in enumerate(nodes):
            if node.left is not None and node.right is not None:
                depths[node_id] = 1 + max(depths[node.left], depths[node.right])
            for producer in producers.get(node_id, ()):
                fanout[producer.left] += 1
                fanout[producer.right] += 1
        starts = {
            node_id for node_id, node in enumerate(nodes) if node.operator is None
        }
        ranked_anchors = sorted(
            value_to_node.values(),
            key=lambda node_id: (
                -fanout[node_id],
                depths[node_id],
                nodes[node_id].value.bit_length(),
                nodes[node_id].value,
            ),
        )
        anchors = set(ranked_anchors[:anchor_limit]) | starts | target_nodes
        anchor_values = sorted(
            ((nodes[node_id].value, node_id) for node_id in anchors),
            key=lambda item: (item[0], item[1]),
        )
        anchor_map = dict(anchor_values)

        for node_id, node in enumerate(nodes):
            if node.operator is None or node_id in target_nodes:
                continue
            value = node.value
            proposals: set[_ValueProducer] = set()
            for anchor_value, anchor_node in anchor_values:
                if anchor_node == node_id:
                    continue
                if value > anchor_value:
                    other_node = anchor_map.get(value - anchor_value)
                    if other_node is not None and other_node != node_id:
                        left, right = sorted((anchor_node, other_node))
                        proposals.add(_ValueProducer("+", left, right))
                elif anchor_value > value:
                    other_node = anchor_map.get(anchor_value - value)
                    if other_node is not None and other_node != node_id:
                        proposals.add(_ValueProducer("-", anchor_node, other_node))
                if value % anchor_value == 0:
                    other_node = anchor_map.get(value // anchor_value)
                    if other_node is not None and other_node != node_id:
                        left, right = sorted((anchor_node, other_node))
                        proposals.add(_ValueProducer("*", left, right))
                if anchor_value % value == 0:
                    other_node = anchor_map.get(anchor_value // value)
                    if other_node is not None and other_node != node_id:
                        proposals.add(_ValueProducer("/", anchor_node, other_node))
                if value + anchor_value <= value_limit:
                    numerator_node = anchor_map.get(value + anchor_value)
                    if numerator_node is not None and numerator_node != node_id:
                        proposals.add(_ValueProducer("-", numerator_node, anchor_node))
                if anchor_value <= value_limit // value:
                    numerator_node = anchor_map.get(value * anchor_value)
                    if numerator_node is not None and numerator_node != node_id:
                        proposals.add(_ValueProducer("/", numerator_node, anchor_node))

            existing = set(producers.get(node_id, ()))
            proposals.difference_update(existing)
            ranked = sorted(
                proposals,
                key=lambda producer: (
                    depths[producer.left] + depths[producer.right],
                    max(depths[producer.left], depths[producer.right]),
                    producer.operator,
                    producer.left,
                    producer.right,
                ),
            )[:producer_limit]
            if ranked:
                producers.setdefault(node_id, []).extend(ranked)

    @staticmethod
    def _add_distributive_factor_rewrites(
        nodes: list[_ValueNode],
        producers: dict[int, list[_ValueProducer]],
        value_to_node: dict[int, int],
        value_limit: int,
        *,
        rewrite_limit: int = 64,
        helper_limit: int = 32,
        pair_limit: int = 10_000,
    ) -> int:
        """Add bounded internal rewrites for ``x*y +/- x*z`` patterns.

        The rewrite creates an authorial helper node for ``y +/- z`` when
        needed, then offers ``x*helper`` as an alternative producer for the
        existing sum or difference node. Producer selection later rejects any
        dependency cycle, and compilation validates register allocation.
        """
        if any(
            isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
            for limit in (rewrite_limit, helper_limit, pair_limit)
        ):
            raise ValueError("Distributive-factoring search limits must be positive integers")

        candidates: set[tuple[int, int, int, _ValueProducer]] = set()
        pair_checks = 0
        source_node_count = len(nodes)
        for node_id in range(source_node_count):
            for sum_producer in tuple(producers.get(node_id, ())):
                if sum_producer.operator not in {"+", "-"}:
                    continue
                left_producers = tuple(producers.get(sum_producer.left, ()))
                right_producers = tuple(producers.get(sum_producer.right, ()))
                for left_producer in left_producers:
                    if left_producer.operator != "*":
                        continue
                    for right_producer in right_producers:
                        if right_producer.operator != "*":
                            continue
                        if pair_checks >= pair_limit:
                            break
                        pair_checks += 1
                        common = set((left_producer.left, left_producer.right)) & set(
                            (right_producer.left, right_producer.right)
                        )
                        for shared_node in common:
                            left_factor = (
                                left_producer.right
                                if left_producer.left == shared_node
                                else left_producer.left
                            )
                            right_factor = (
                                right_producer.right
                                if right_producer.left == shared_node
                                else right_producer.left
                            )
                            left_factor_value = nodes[left_factor].value
                            right_factor_value = nodes[right_factor].value
                            if sum_producer.operator == "+":
                                helper_value = left_factor_value + right_factor_value
                                helper_producer = _ValueProducer(
                                    "+", *sorted((left_factor, right_factor))
                                )
                            else:
                                if left_factor_value <= right_factor_value:
                                    continue
                                helper_value = left_factor_value - right_factor_value
                                helper_producer = _ValueProducer(
                                    "-", left_factor, right_factor
                                )
                            if not 1 <= helper_value <= value_limit:
                                continue
                            if nodes[shared_node].value * helper_value != nodes[node_id].value:
                                continue
                            helper_node = value_to_node.get(helper_value)
                            if helper_node == node_id:
                                continue
                            candidates.add(
                                (
                                    node_id,
                                    helper_value,
                                    shared_node,
                                    helper_producer,
                                )
                            )
                    if pair_checks >= pair_limit:
                        break
                if pair_checks >= pair_limit:
                    break
            if pair_checks >= pair_limit:
                break

        added = 0
        new_helpers = 0
        for node_id, helper_value, shared_node, helper_producer in sorted(
            candidates,
            key=lambda item: (
                item[0], item[1], item[3].operator, item[3].left, item[3].right
            ),
        ):
            if added >= rewrite_limit:
                break
            helper_node = value_to_node.get(helper_value)
            if helper_node is None:
                if added >= rewrite_limit or new_helpers >= helper_limit:
                    continue
                helper_node = len(nodes)
                nodes.append(
                    _ValueNode(
                        helper_value,
                        helper_producer.operator,
                        helper_producer.left,
                        helper_producer.right,
                    )
                )
                value_to_node[helper_value] = helper_node
                producers[helper_node] = [helper_producer]
                new_helpers += 1
            elif nodes[helper_node].operator is not None:
                options = producers.setdefault(helper_node, [])
                if helper_producer not in options:
                    options.append(helper_producer)
            if helper_node == node_id:
                continue
            output_producer = _ValueProducer(
                "*", *sorted((shared_node, helper_node))
            )
            options = producers.setdefault(node_id, [])
            if output_producer in options:
                continue
            if added >= rewrite_limit:
                continue
            options.append(output_producer)
            added += 1
        return added

    @staticmethod
    def _optimize_candidate_graph(
        puzzle: Puzzle,
        nodes: list[_ValueNode],
        value_to_node: dict[int, int],
        producers: dict[int, list[_ValueProducer]],
        incumbent: list[Instruction],
        original_result,
        search_two_step_target_recipes: bool,
        two_step_anchor_limit: int = 256,
        producer_search_limit: int = 4,
        schedule_beam_width: int = 0,
        schedule_layer_state_limit: int = 256,
    ) -> list[Instruction]:
        """Select and compile an acyclic producer graph from candidate inputs."""
        target_nodes = {value_to_node[target] for target in puzzle.targets}
        choices: dict[int, int] = {}
        selected = ValueDagCompactor._select_producers(nodes, producers, target_nodes, choices)
        if selected is None:
            return incumbent
        selected_nodes, retained, topological_order = selected
        ValueDagCompactor._add_target_rewrites(
            nodes,
            producers,
            target_nodes,
            value_to_node,
            puzzle.value_limit,
            search_two_step_target_recipes,
            two_step_anchor_limit,
        )
        best = ValueDagCompactor._compile_best(
            puzzle, selected_nodes, retained, topological_order, incumbent, original_result,
            schedule_beam_width, schedule_layer_state_limit,
        )

        while True:
            changed = False
            for node_id in sorted(retained):
                options = producers.get(node_id, ())
                for producer_index in range(1, min(len(options), producer_search_limit + 1)):
                    trial_choices = choices.copy()
                    trial_choices[node_id] = producer_index
                    trial = ValueDagCompactor._select_producers(
                        nodes, producers, target_nodes, trial_choices
                    )
                    if trial is None:
                        continue
                    trial_nodes, trial_retained, trial_order = trial
                    candidate = ValueDagCompactor._compile_best(
                        puzzle,
                        trial_nodes,
                        trial_retained,
                        trial_order,
                        best,
                        original_result,
                        schedule_beam_width,
                        schedule_layer_state_limit,
                    )
                    if len(candidate) < len(best):
                        choices = trial_choices
                        selected_nodes = trial_nodes
                        retained = trial_retained
                        topological_order = trial_order
                        best = candidate
                        changed = True
                        break
                if changed:
                    break
            if changed:
                continue

            mutations: list[tuple[int, int, int]] = []
            for node_id in sorted(retained):
                options = producers.get(node_id, ())
                for producer_index in range(1, min(len(options), producer_search_limit + 1)):
                    trial_choices = choices.copy()
                    trial_choices[node_id] = producer_index
                    trial = ValueDagCompactor._select_producers(
                        nodes, producers, target_nodes, trial_choices
                    )
                    if trial is not None:
                        _, trial_retained, _ = trial
                        mutations.append((len(trial_retained), node_id, producer_index))
            mutations.sort()
            mutations = mutations[:8]
            for mutation_index, (_, first_node, first_producer) in enumerate(mutations):
                for _, second_node, second_producer in mutations[mutation_index + 1 :]:
                    if first_node == second_node:
                        continue
                    trial_choices = choices.copy()
                    trial_choices[first_node] = first_producer
                    trial_choices[second_node] = second_producer
                    trial = ValueDagCompactor._select_producers(
                        nodes, producers, target_nodes, trial_choices
                    )
                    if trial is None:
                        continue
                    trial_nodes, trial_retained, trial_order = trial
                    candidate = ValueDagCompactor._compile_best(
                        puzzle,
                        trial_nodes,
                        trial_retained,
                        trial_order,
                        incumbent,
                        original_result,
                        schedule_beam_width,
                        schedule_layer_state_limit,
                    )
                    if len(candidate) < len(best):
                        choices = trial_choices
                        selected_nodes = trial_nodes
                        retained = trial_retained
                        topological_order = trial_order
                        best = candidate
                        changed = True
                        break
                if changed:
                    break
            if not changed:
                break
        return best

    @staticmethod
    def _add_target_rewrites(
        nodes: list[_ValueNode],
        producers: dict[int, list[_ValueProducer]],
        targets: set[int],
        value_to_node: dict[int, int],
        value_limit: int,
        search_two_step: bool = False,
        two_step_anchor_limit: int = 256,
    ) -> None:
        """Add short target recipes using values already observed in the input DAG.

        Unlike observed-producer rewrites, these proposals need not occur in the
        source program. They are bounded to target nodes and ranked by the
        topological depth of their operands; cyclic proposals are rejected later
        by ``_select_producers``.
        """
        if not isinstance(search_two_step, bool):
            raise ValueError("search_two_step must be a boolean")
        if (
            isinstance(two_step_anchor_limit, bool)
            or not isinstance(two_step_anchor_limit, int)
            or two_step_anchor_limit < 1
        ):
            raise ValueError("two_step_anchor_limit must be a positive integer")
        depths = [0] * len(nodes)
        for node_id, node in enumerate(nodes):
            if node.left is not None and node.right is not None:
                depths[node_id] = 1 + max(depths[node.left], depths[node.right])

        values = tuple(value_to_node)
        two_step_values = values
        if search_two_step and len(values) > two_step_anchor_limit:
            fanout: Counter[int] = Counter()
            for options in producers.values():
                for producer in options:
                    fanout[producer.left] += 1
                    fanout[producer.right] += 1
            starts = {
                node_id
                for node_id, node in enumerate(nodes)
                if node.operator is None
            }
            required = starts | targets
            ranked_nodes = sorted(
                value_to_node.values(),
                key=lambda node_id: (
                    -fanout[node_id],
                    depths[node_id],
                    nodes[node_id].value.bit_length(),
                    nodes[node_id].value,
                ),
            )
            selected_nodes = required | set(ranked_nodes[:two_step_anchor_limit])
            two_step_values = tuple(
                nodes[node_id].value
                for node_id in sorted(selected_nodes, key=lambda item: nodes[item].value)
            )
        two_step_recipes: dict[int, set[_ValueProducer]] = {}
        if search_two_step:
            helper_uses: dict[int, set[tuple[int, str, int]]] = {}
            for target_node in targets:
                target = nodes[target_node].value
                if nodes[target_node].operator is None:
                    continue
                uses = helper_uses.setdefault(target_node, set())
                for anchor_value in two_step_values:
                    anchor_node = value_to_node[anchor_value]
                    complements: list[tuple[int, str]] = []
                    if anchor_value < target:
                        complements.append((target - anchor_value, "+"))
                    if anchor_value > target:
                        complements.append((anchor_value - target, "-"))
                    if target % anchor_value == 0:
                        complements.append((target // anchor_value, "*"))
                    if anchor_value % target == 0:
                        complements.append((anchor_value // target, "/"))
                    if target + anchor_value <= value_limit:
                        complements.append((target + anchor_value, "-"))
                    if anchor_value <= value_limit // target:
                        complements.append((target * anchor_value, "/"))
                    for helper_value, target_operator in complements:
                        if helper_value > 0 and helper_value not in value_to_node:
                            uses.add((anchor_node, target_operator, helper_value))

            helper_values = {
                helper_value
                for uses in helper_uses.values()
                for _, _, helper_value in uses
            }
            helper_producers: dict[int, set[_ValueProducer]] = {
                value: set() for value in helper_values
            }
            for left_index, left_value in enumerate(two_step_values):
                left_node = value_to_node[left_value]
                for right_value in two_step_values[: left_index + 1]:
                    right_node = value_to_node[right_value]
                    if left_value + right_value <= value_limit:
                        result = left_value + right_value
                        if result in helper_producers:
                            first, second = sorted((left_node, right_node))
                            helper_producers[result].add(
                                _ValueProducer("+", first, second)
                            )
                    if left_value > right_value:
                        result = left_value - right_value
                        if result in helper_producers:
                            helper_producers[result].add(
                                _ValueProducer("-", left_node, right_node)
                            )
                    elif right_value > left_value:
                        result = right_value - left_value
                        if result in helper_producers:
                            helper_producers[result].add(
                                _ValueProducer("-", right_node, left_node)
                            )
                    if left_value <= value_limit // right_value:
                        result = left_value * right_value
                        if result in helper_producers:
                            first, second = sorted((left_node, right_node))
                            helper_producers[result].add(
                                _ValueProducer("*", first, second)
                            )
                    if left_value % right_value == 0:
                        result = left_value // right_value
                        if result in helper_producers:
                            helper_producers[result].add(
                                _ValueProducer("/", left_node, right_node)
                            )
                    if right_value % left_value == 0:
                        result = right_value // left_value
                        if result in helper_producers:
                            helper_producers[result].add(
                                _ValueProducer("/", right_node, left_node)
                            )

            helper_nodes: dict[int, int] = {}
            for helper_value, candidates in helper_producers.items():
                if not candidates:
                    continue
                ranked = sorted(
                    candidates,
                    key=lambda producer: (
                        depths[producer.left] + depths[producer.right],
                        max(depths[producer.left], depths[producer.right]),
                        producer.operator,
                        producer.left,
                        producer.right,
                    ),
                )
                helper_node = len(nodes)
                helper_nodes[helper_value] = helper_node
                first = ranked[0]
                nodes.append(
                    _ValueNode(helper_value, first.operator, first.left, first.right)
                )
                producers[helper_node] = ranked
                depths.append(1 + max(depths[first.left], depths[first.right]))

            for target_node, uses in helper_uses.items():
                recipes = two_step_recipes.setdefault(target_node, set())
                for anchor_node, target_operator, helper_value in uses:
                    helper_node = helper_nodes.get(helper_value)
                    if helper_node is None:
                        continue
                    if target_operator in {"+", "*"}:
                        left_node, right_node = sorted((anchor_node, helper_node))
                    elif target_operator == "-":
                        if nodes[target_node].value == nodes[anchor_node].value - helper_value:
                            left_node, right_node = anchor_node, helper_node
                        else:
                            left_node, right_node = helper_node, anchor_node
                    elif target_operator == "/":
                        target = nodes[target_node].value
                        if nodes[anchor_node].value // helper_value == target:
                            left_node, right_node = anchor_node, helper_node
                        else:
                            left_node, right_node = helper_node, anchor_node
                    else:
                        raise AssertionError("Unexpected two-step target operator")
                    recipes.add(_ValueProducer(target_operator, left_node, right_node))

        for target_node in targets:
            target = nodes[target_node].value
            if nodes[target_node].operator is None:
                continue
            options = producers.setdefault(target_node, [])
            existing = set(options)
            proposals: set[_ValueProducer] = set()

            for left_value in values:
                left_node = value_to_node[left_value]
                if left_value >= target:
                    right_node = value_to_node.get(left_value - target)
                    if right_node is not None and left_value > target:
                        proposals.add(_ValueProducer("-", left_node, right_node))
                else:
                    right_node = value_to_node.get(target - left_value)
                    if right_node is not None:
                        a, b = sorted((left_node, right_node))
                        proposals.add(_ValueProducer("+", a, b))

                if target % left_value == 0:
                    right_node = value_to_node.get(target // left_value)
                    if right_node is not None:
                        a, b = sorted((left_node, right_node))
                        proposals.add(_ValueProducer("*", a, b))

                if left_value <= value_limit // target:
                    numerator_node = value_to_node.get(target * left_value)
                    if numerator_node is not None:
                        proposals.add(_ValueProducer("/", numerator_node, left_node))

                numerator_node = value_to_node.get(target + left_value)
                if numerator_node is not None:
                    proposals.add(_ValueProducer("-", numerator_node, left_node))

            proposals.difference_update(existing)
            proposals.update(two_step_recipes.get(target_node, ()))
            ranked = sorted(
                set(options[1:]) | proposals,
                key=lambda producer: (
                    depths[producer.left] + depths[producer.right],
                    max(depths[producer.left], depths[producer.right]),
                    producer.operator,
                    producer.left,
                    producer.right,
                ),
            )
            options[:] = options[:1] + ranked

    @staticmethod
    def _select_producers(
        nodes: list[_ValueNode],
        producers: dict[int, list[_ValueProducer]],
        targets: set[int],
        choices: dict[int, int],
    ) -> tuple[list[_ValueNode], set[int], list[int]] | None:
        """Build an acyclic target cone using the selected observed producers."""
        selected_nodes = nodes.copy()
        retained: set[int] = set()
        visiting: set[int] = set()
        order: list[int] = []

        def visit(node_id: int) -> bool:
            if node_id in retained:
                return True
            if node_id in visiting:
                return False
            visiting.add(node_id)
            node = nodes[node_id]
            options = producers.get(node_id)
            if options:
                producer = options[choices.get(node_id, 0)]
                selected_nodes[node_id] = _ValueNode(
                    node.value, producer.operator, producer.left, producer.right
                )
                node = selected_nodes[node_id]
            for dependency in (node.left, node.right):
                if dependency is not None and not visit(dependency):
                    return False
            visiting.remove(node_id)
            retained.add(node_id)
            order.append(node_id)
            return True

        for target_node in targets:
            if not visit(target_node):
                return None
        return selected_nodes, retained, order

    @staticmethod
    def _compile_best(
        puzzle: Puzzle,
        nodes: list[_ValueNode],
        retained: set[int],
        topological_order: list[int],
        incumbent: list[Instruction],
        original_result,
        schedule_beam_width: int = 0,
        schedule_layer_state_limit: int = 256,
    ) -> list[Instruction]:
        """Return the shortest replay-valid result from available DAG schedules."""
        schedules = [
            topological_order,
            ValueDagCompactor._pressure_order(nodes, retained),
        ]
        if schedule_beam_width:
            schedules.extend(
                ValueDagCompactor._beam_topological_orders(
                    nodes, retained, width=schedule_beam_width,
                    layer_state_limit=schedule_layer_state_limit,
                )
            )
        best = incumbent
        for schedule in schedules:
            compacted = ValueDagCompactor._compile_schedule(
                puzzle, nodes, retained, schedule
            )
            if compacted is None or len(compacted) >= len(best):
                continue
            try:
                result = simulate(puzzle, compacted)
            except ProgramError:
                continue
            if result.covered_targets == original_result.covered_targets:
                best = compacted
        return best

    @staticmethod
    def _pressure_order(nodes: list[_ValueNode], retained: set[int]) -> list[int]:
        """Topologically schedule retained operations to release values early."""
        operations = {
            node_id for node_id in retained if nodes[node_id].operator is not None
        }
        remaining_uses: Counter[int] = Counter()
        for node_id in operations:
            node = nodes[node_id]
            for dependency in (node.left, node.right):
                if dependency is not None:
                    remaining_uses[dependency] += 1

        emitted = {node_id for node_id in retained if nodes[node_id].operator is None}
        live = {node_id for node_id in emitted if remaining_uses[node_id]}
        schedule: list[int] = []
        unscheduled = operations.copy()
        while len(schedule) < len(operations):
            ready = [
                node_id
                for node_id in unscheduled
                if all(
                    dependency in emitted
                    for dependency in (nodes[node_id].left, nodes[node_id].right)
                    if dependency is not None
                )
            ]
            if not ready:
                raise AssertionError("Value DAG contains a cycle")

            def projected_live_count(node_id: int) -> tuple[int, int, int]:
                node = nodes[node_id]
                dependencies = Counter(
                    dependency
                    for dependency in (node.left, node.right)
                    if dependency is not None
                )
                next_live = len(live)
                for dependency, uses_here in dependencies.items():
                    if remaining_uses[dependency] == uses_here:
                        next_live -= 1
                if remaining_uses[node_id]:
                    next_live += 1
                return next_live, -remaining_uses[node_id], node_id

            selected = min(ready, key=projected_live_count)
            node = nodes[selected]
            for dependency in (node.left, node.right):
                if dependency is None:
                    continue
                remaining_uses[dependency] -= 1
                if not remaining_uses[dependency]:
                    live.discard(dependency)
            emitted.add(selected)
            unscheduled.remove(selected)
            if remaining_uses[selected]:
                live.add(selected)
            schedule.append(selected)
        return schedule

    @staticmethod
    def _beam_topological_orders(
        nodes: list[_ValueNode],
        retained: set[int],
        *,
        width: int = 8,
        layer_state_limit: int = 256,
    ) -> list[list[int]]:
        """Enumerate schedules with bounded successor expansions at each depth.

        Prefixes are ranked by peak live values so far, then their current live
        count and stable node order. The per-depth bound keeps deep DAGs usable.
        """
        if (
            isinstance(width, bool)
            or not isinstance(width, int)
            or width < 1
            or isinstance(layer_state_limit, bool)
            or not isinstance(layer_state_limit, int)
            or layer_state_limit < 1
        ):
            raise ValueError("Beam width and per-layer state limit must be positive")
        operations = {node_id for node_id in retained if nodes[node_id].operator is not None}
        uses: Counter[int] = Counter()
        for node_id in operations:
            node = nodes[node_id]
            for dependency in (node.left, node.right):
                if dependency is not None:
                    uses[dependency] += 1
        starts = {node_id for node_id in retained if nodes[node_id].operator is None}
        # State stores schedule, emitted operations, live values, remaining uses.
        frontier = [
            ((), frozenset(starts), frozenset(n for n in starts if uses[n]), tuple(sorted(uses.items())))
        ]
        peak_live = {(): len(frontier[0][2])}
        completed: list[tuple[int, ...]] = []
        while frontier and len(completed) < width:
            next_states = []
            layer_states = 0
            for schedule, emitted, live, remaining_items in frontier:
                if len(schedule) == len(operations):
                    completed.append(schedule)
                    continue
                remaining = dict(remaining_items)
                ready = sorted(
                    node_id for node_id in operations
                    if node_id not in emitted
                    and all(dependency in emitted for dependency in (nodes[node_id].left, nodes[node_id].right) if dependency is not None)
                )
                if not ready:
                    raise AssertionError("Value DAG contains a cycle")
                for node_id in ready:
                    if layer_states >= layer_state_limit:
                        break
                    after_uses = remaining.copy()
                    after_live = set(live)
                    for dependency in (nodes[node_id].left, nodes[node_id].right):
                        if dependency is not None:
                            after_uses[dependency] -= 1
                            if after_uses[dependency] == 0:
                                after_live.discard(dependency)
                    if after_uses.get(node_id, 0):
                        after_live.add(node_id)
                    after_emitted = set(emitted)
                    after_emitted.add(node_id)
                    state = (
                        (*schedule, node_id),
                        frozenset(after_emitted),
                        frozenset(after_live),
                        tuple(sorted(after_uses.items())),
                    )
                    next_states.append((len(after_live), state[0], state))
                    peak_live[state[0]] = max(peak_live[schedule], len(after_live))
                    layer_states += 1
                if layer_states >= layer_state_limit:
                    break
            next_states.sort(key=lambda item: (peak_live[item[1]], item[0], item[1]))
            frontier = [state for _, _, state in next_states[:width]]
        unique = list(dict.fromkeys(completed))
        return [list(order) for order in unique]

    @staticmethod
    def _compile_schedule(
        puzzle: Puzzle,
        nodes: list[_ValueNode],
        retained: set[int],
        schedule: list[int],
    ) -> list[Instruction] | None:
        """Allocate the selected DAG schedule into physical registers."""
        positions = {node_id: index for index, node_id in enumerate(schedule)}
        last_use = {node_id: -1 for node_id in retained}
        for node_id in schedule:
            node = nodes[node_id]
            for dependency in (node.left, node.right):
                if dependency is not None:
                    last_use[dependency] = max(last_use[dependency], positions[node_id])

        node_to_register: dict[int, int] = {}
        register_to_node: list[int | None] = [None] * puzzle.registers
        starting_nodes = {
            node.value: node_id
            for node_id, node in enumerate(nodes)
            if node.operator is None
        }
        for register, value in enumerate(puzzle.starting_values):
            node_id = starting_nodes[value]
            if node_id not in node_to_register:
                node_to_register[node_id] = register
                register_to_node[register] = node_id

        compacted: list[Instruction] = []
        for position, node_id in enumerate(schedule):
            node = nodes[node_id]
            if node.operator is None:
                continue
            assert node.left is not None and node.right is not None
            left_register = node_to_register.get(node.left)
            right_register = node_to_register.get(node.right)
            if left_register is None or right_register is None:
                return None

            for register, previous_node in enumerate(register_to_node):
                if previous_node is not None and last_use.get(previous_node, -1) < position:
                    register_to_node[register] = None
                    node_to_register.pop(previous_node, None)

            def destination_rank(register: int) -> tuple[int, int]:
                owner = register_to_node[register]
                if owner is None:
                    return (0 if register >= len(puzzle.starting_values) else 1, register)
                if last_use.get(owner, -1) <= position:
                    return (2 if register in (left_register, right_register) else 3, register)
                return (4, register)

            destination = min(range(puzzle.registers), key=destination_rank)
            owner = register_to_node[destination]
            if owner is not None and last_use.get(owner, -1) > position:
                return None
            if owner is not None:
                node_to_register.pop(owner, None)
            compacted.append(
                Instruction(node.operator, left_register, right_register, destination)
            )
            register_to_node[destination] = node_id
            node_to_register[node_id] = destination
        return compacted


class DeadCodeEliminator:
    """Remove instructions that do not contribute to required target coverage."""

    @staticmethod
    def optimize(
        puzzle: Puzzle,
        program: Iterable[Instruction],
        *,
        strategy: str = "first",
    ) -> list[Instruction]:
        """Return a shorter equivalent program by tracing target dependencies.

        ``first`` retains the first producer of each target. ``greedy-cone``
        compares all observed producers and favors dependency cones shared by
        multiple targets. Every result is replayed, and the greedy result is
        accepted only when it is shorter than the first-producer result.
        """
        if strategy not in {"first", "greedy-cone"}:
            raise ValueError("strategy must be 'first' or 'greedy-cone'")
        instructions = tuple(program)
        original_result = simulate(puzzle, instructions)
        registers = list(puzzle.starting_values) + [None] * (
            puzzle.registers - len(puzzle.starting_values)
        )
        producers: list[int | None] = [None] * puzzle.registers
        dependencies: list[set[int]] = []
        target_producers: dict[int, list[int]] = {}
        uncovered_targets = set(puzzle.targets).difference(puzzle.starting_values)

        for index, instruction in enumerate(instructions):
            left = registers[instruction.source_a]
            right = registers[instruction.source_b]
            if left is None or right is None:
                raise AssertionError("Validated program unexpectedly reads an empty register")

            source_producers = {
                producers[instruction.source_a],
                producers[instruction.source_b],
            }
            dependencies.append(
                {producer for producer in source_producers if producer is not None}
            )

            if instruction.operator == "+":
                value = left + right
            elif instruction.operator == "-":
                value = left - right
            elif instruction.operator == "*":
                value = left * right
            else:
                value = left // right

            registers[instruction.destination] = value
            producers[instruction.destination] = index
            if value in uncovered_targets:
                target_producers.setdefault(value, []).append(index)

        if target_producers.keys() != uncovered_targets:
            raise AssertionError("Validated program did not record every uncovered target")

        first_retained = set(indices[0] for indices in target_producers.values())
        pending = list(first_retained)
        while pending:
            index = pending.pop()
            for dependency in dependencies[index]:
                if dependency not in first_retained:
                    first_retained.add(dependency)
                    pending.append(dependency)
        first_program = [
            instruction
            for index, instruction in enumerate(instructions)
            if index in first_retained
        ]
        first_result = simulate(puzzle, first_program)
        if first_result.covered_targets != original_result.covered_targets:
            raise AssertionError("Dead-code elimination changed target coverage")
        if strategy == "first":
            return first_program

        cones = {
            index: DeadCodeEliminator._dependency_cone(index, dependencies)
            for indices in target_producers.values()
            for index in indices
        }
        retained = DeadCodeEliminator._select_target_cones(target_producers, cones)
        candidate = [
            instruction
            for index, instruction in enumerate(instructions)
            if index in retained
        ]
        try:
            candidate_result = simulate(puzzle, candidate)
        except ProgramError:
            return first_program
        if (
            candidate_result.covered_targets != original_result.covered_targets
            or len(candidate) >= len(first_program)
        ):
            return first_program
        return candidate

    @staticmethod
    def _dependency_cone(index: int, dependencies: list[set[int]]) -> set[int]:
        """Return an instruction and every producer needed by its inputs."""
        cone = {index}
        pending = [index]
        while pending:
            current = pending.pop()
            for dependency in dependencies[current]:
                if dependency not in cone:
                    cone.add(dependency)
                    pending.append(dependency)
        return cone

    @staticmethod
    def _select_target_cones(
        target_producers: dict[int, list[int]],
        cones: dict[int, set[int]],
    ) -> set[int]:
        """Greedily choose producer cones with the lowest added cost per target."""
        retained: set[int] = set()
        uncovered = set(target_producers)
        while uncovered:
            choices = []
            for target in sorted(uncovered):
                for producer in target_producers[target]:
                    cone = cones[producer]
                    added = len(cone - retained)
                    newly_covered = sum(
                        any(candidate in cone for candidate in target_producers[other])
                        for other in uncovered
                    )
                    choices.append(
                        (
                            added / newly_covered,
                            added,
                            -newly_covered,
                            producer,
                            target,
                        )
                    )
            _, _, _, producer, target = min(choices)
            retained.update(cones[producer])
            uncovered.remove(target)
            uncovered.difference_update(
                other
                for other in tuple(uncovered)
                if any(candidate in retained for candidate in target_producers[other])
            )
        return retained
