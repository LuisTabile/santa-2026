"""Discover and synthesize shared approximate-product target structures."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from bisect import bisect_left, bisect_right
from math import isqrt
from typing import Iterable

from .models import Instruction, Puzzle
from .optimizer import (
    ValueDagCompactor,
    _ValueNode,
    _ValueProducer,
)
from .simulator import simulate
from .solver import BinaryConstructionSolver


@dataclass(frozen=True, slots=True)
class ProductRoute:
    """Represent one target as a scaled product plus a signed residual."""

    target: int
    left_hub: int
    right_hub: int
    multiplier: int
    residual: int


@dataclass(frozen=True, slots=True)
class ProductSumRoute:
    """Represent a target as a signed sum of two products plus a residual."""

    target: int
    first_left: int
    first_right: int
    second_left: int
    second_right: int
    subtract_second: bool
    residual: int


@dataclass(frozen=True, slots=True)
class ScaledDifferenceRoute:
    """Represent a target using a scaled difference between two other values."""

    target: int
    anchor: int
    left: int
    right: int
    scale: int
    direction: int
    residual: int


@dataclass(frozen=True, slots=True)
class SharedDifferenceRoute:
    """Represent one target as a small quotient of a shared target difference."""

    modulus: int
    pivot_left: int
    pivot_right: int
    target: int
    quotient: int
    residual: int


def discover_shared_difference_routes(
    puzzle: Puzzle,
    *,
    residual_limit: int = 16,
    minimum_modulus: int = 64,
    minimum_consumers: int = 3,
    modulus_limit: int = 16,
) -> tuple[SharedDifferenceRoute, ...]:
    """Find large target differences that compress several other targets.

    For a pivot pair ``a, b``, the candidate modulus is ``abs(a - b)``. Other
    targets are represented as ``q * modulus + residual`` with a centered
    residual. The pivot targets remain ordinary required outputs, so the graph
    optimizer can choose whether their difference is worth materializing.
    """
    if (
        residual_limit < 0
        or minimum_modulus < 1
        or minimum_consumers < 1
        or modulus_limit < 1
    ):
        raise ValueError("Search limits must be positive, except residual_limit may be zero")

    target_values = set(puzzle.targets)
    known_values = target_values.union(puzzle.starting_values)
    candidates: dict[int, tuple[tuple[int, int, int, int], tuple[SharedDifferenceRoute, ...]]] = {}
    for left_index, pivot_left in enumerate(puzzle.targets):
        for pivot_right in puzzle.targets[:left_index]:
            modulus = pivot_left - pivot_right
            if (
                modulus < minimum_modulus
                or modulus in known_values
                or modulus > puzzle.value_limit
            ):
                continue
            routes: list[SharedDifferenceRoute] = []
            estimated_saving = 0
            for target in puzzle.targets:
                if target in (pivot_left, pivot_right):
                    continue
                quotient, residual = divmod(target, modulus)
                if residual * 2 > modulus:
                    quotient += 1
                    residual -= modulus
                if quotient < 1 or abs(residual) > residual_limit:
                    continue
                routes.append(
                    SharedDifferenceRoute(
                        modulus,
                        pivot_left,
                        pivot_right,
                        target,
                        quotient,
                        residual,
                    )
                )
                target_cost = target.bit_length() + target.bit_count()
                quotient_cost = quotient.bit_length() + quotient.bit_count()
                residual_cost = (
                    abs(residual).bit_length() + abs(residual).bit_count()
                    if residual > 0
                    else 0
                )
                estimated_saving += max(0, target_cost - quotient_cost - residual_cost - 3)
            if len(routes) < minimum_consumers:
                continue
            rank = (estimated_saving, len(routes), modulus.bit_length(), -modulus)
            current = candidates.get(modulus)
            if current is None or rank > current[0]:
                candidates[modulus] = (rank, tuple(routes))

    selected = sorted(
        candidates.values(),
        key=lambda item: (item[0], tuple(route.target for route in item[1])),
        reverse=True,
    )[:modulus_limit]
    return tuple(
        sorted(
            (route for _, routes in selected for route in routes),
            key=lambda route: (
                route.modulus,
                route.pivot_left,
                route.pivot_right,
                route.target,
            ),
        )
    )


def synthesize_shared_difference_candidate(
    puzzle: Puzzle,
    incumbent: Iterable[Instruction],
    routes: Iterable[SharedDifferenceRoute],
    *,
    milp_time_limit: float = 1.0,
) -> list[Instruction]:
    """Add shared target-difference routes and select a replay-valid DAG."""
    incumbent_program = list(incumbent)
    routes = tuple(routes)
    if not routes:
        return incumbent_program
    original_result = simulate(puzzle, incumbent_program)

    helper_values = {
        value
        for route in routes
        for value in (route.quotient, abs(route.residual))
        if value > 0 and value not in puzzle.starting_values
    }
    source_programs = [incumbent_program]
    if helper_values:
        helper_puzzle = Puzzle(
            f"{puzzle.puzzle_id}-shared-differences",
            puzzle.starting_values,
            tuple(sorted(helper_values)),
            puzzle.value_limit,
            puzzle.registers,
        )
        helper_program = BinaryConstructionSolver().solve(
            helper_puzzle,
            use_shallow=False,
        )
        simulate(helper_puzzle, helper_program)
        source_programs.append(helper_program)

    nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
        puzzle,
        source_programs,
    )

    def ensure_node(value: int, producer: _ValueProducer) -> int:
        node_id = value_to_node.get(value)
        if node_id is not None:
            if nodes[node_id].operator is not None:
                options = producers.setdefault(node_id, [])
                if producer not in options:
                    options.append(producer)
            return node_id
        node_id = len(nodes)
        nodes.append(_ValueNode(value, producer.operator, producer.left, producer.right))
        value_to_node[value] = node_id
        producers[node_id] = [producer]
        return node_id

    difference_nodes: dict[int, int] = {}
    for route in routes:
        pivot_left = value_to_node[route.pivot_left]
        pivot_right = value_to_node[route.pivot_right]
        difference_nodes[route.modulus] = ensure_node(
            route.modulus,
            _ValueProducer("-", pivot_left, pivot_right),
        )

    for route in routes:
        modulus_node = difference_nodes[route.modulus]
        quotient_node = value_to_node[route.quotient]
        product = route.quotient * route.modulus
        if product > puzzle.value_limit:
            continue
        product_node = ensure_node(
            product,
            _ValueProducer("*", quotient_node, modulus_node),
        )
        if route.residual == 0:
            continue
        target_node = value_to_node[route.target]
        residual_node = value_to_node[abs(route.residual)]
        producer = _ValueProducer(
            "+" if route.residual > 0 else "-",
            product_node,
            residual_node,
        )
        options = producers.setdefault(target_node, [])
        if producer not in options:
            options.insert(0, producer)

    try:
        candidate = ValueDagCompactor._optimize_candidate_graph_milp(
            puzzle,
            nodes,
            value_to_node,
            producers,
            incumbent_program,
            original_result,
            False,
            milp_time_limit,
        )
    except RuntimeError:
        candidate = incumbent_program
    if len(candidate) >= len(incumbent_program):
        candidate = ValueDagCompactor._optimize_candidate_graph(
            puzzle,
            nodes,
            value_to_node,
            producers,
            incumbent_program,
            original_result,
            False,
            producer_search_limit=min(8, max(4, len(routes))),
        )
    simulate(puzzle, candidate)
    return candidate if len(candidate) < len(incumbent_program) else incumbent_program


def discover_scaled_difference_routes(
    puzzle: Puzzle,
    *,
    residual_limit: int = 16,
    scale_limit: int = 1024,
    routes_per_target: int = 4,
) -> tuple[ScaledDifferenceRoute, ...]:
    """Find bounded identities ``target = anchor +/- scale * (left - right) + residual``.

    The miner uses only starting values and puzzle targets. It ranks routes by
    their local operation count and the estimated cost of constructing scale
    and residual constants; graph selection later accounts for actual sharing.
    """
    if residual_limit < 0 or scale_limit < 1 or routes_per_target < 1:
        raise ValueError("Search limits must be positive, except residual_limit may be zero")

    starts = set(puzzle.starting_values)
    values = sorted(starts.union(puzzle.targets))
    known = starts.union(puzzle.targets)
    pairs = [
        (left, right, left - right)
        for index, left in enumerate(values)
        for right in values[:index]
        if left > right
    ]
    routes_by_target: dict[
        int, list[tuple[tuple[int, ...], ScaledDifferenceRoute]]
    ] = defaultdict(list)

    for target in puzzle.targets:
        if target in starts:
            continue
        for anchor in values:
            if anchor == target:
                continue
            distance = abs(target - anchor)
            for left, right, difference in pairs:
                if target in (left, right):
                    continue
                nearest = max(1, (distance + difference // 2) // difference)
                for scale in range(
                    max(1, nearest - 1),
                    min(scale_limit, nearest + 1) + 1,
                ):
                    scaled_difference = scale * difference
                    if scaled_difference > puzzle.value_limit:
                        continue
                    for direction in (-1, 1):
                        expected = anchor + direction * scaled_difference
                        if not 1 <= expected <= puzzle.value_limit:
                            continue
                        residual = target - expected
                        if abs(residual) > residual_limit:
                            continue
                        route = ScaledDifferenceRoute(
                            target,
                            anchor,
                            left,
                            right,
                            scale,
                            direction,
                            residual,
                        )
                        operation_cost = (
                            int(difference not in known)
                            + int(scale != 1 and scaled_difference not in known)
                            + int(expected not in known)
                            + int(residual != 0)
                        )
                        helper_cost = sum(
                            value.bit_length()
                            for value in (scale, abs(residual))
                            if value > 1 and value not in known
                        )
                        rank = (
                            operation_cost + helper_cost,
                            abs(residual),
                            scale,
                            difference,
                            anchor,
                            left,
                            right,
                            direction,
                        )
                        routes_by_target[target].append((rank, route))

    selected: list[ScaledDifferenceRoute] = []
    for candidates in routes_by_target.values():
        unique = {route: rank for rank, route in candidates}
        selected.extend(
            route
            for route, _ in sorted(unique.items(), key=lambda item: (item[1], item[0]))[
                :routes_per_target
            ]
        )
    return tuple(
        sorted(
            selected,
            key=lambda route: (
                route.target,
                route.scale,
                route.residual,
                route.anchor,
                route.left,
                route.right,
                route.direction,
            ),
        )
    )


def discover_product_routes(
    puzzle: Puzzle,
    *,
    residual_limit: int = 256,
    multiplier_limit: int = 64,
    hub_limit: int = 24,
    routes_per_target: int = 8,
) -> tuple[ProductRoute, ...]:
    """Recover repeated near-products from target-only arithmetic evidence.

    Approximate square roots seed candidate hubs. Quotients of other targets by
    those roots add possible partners. Candidate pairs are retained only when
    their scaled product reconstructs a target with a small exact residual.
    """
    if (
        residual_limit < 0
        or multiplier_limit < 1
        or hub_limit < 1
        or routes_per_target < 1
    ):
        raise ValueError("Search limits must be positive, except residual_limit may be zero")

    def tolerance(target: int) -> int:
        """Scale the absolute residual cap down for small targets."""
        if residual_limit == 0:
            return 0
        return min(residual_limit, max(8, isqrt(target) // 4))

    square_hubs: set[int] = set()
    hub_evidence: Counter[int] = Counter()
    for target in puzzle.targets:
        lower_root = isqrt(target)
        for hub in {lower_root, lower_root + 1}:
            if hub > 1 and hub <= puzzle.value_limit:
                if abs(target - hub * hub) <= tolerance(target):
                    square_hubs.add(hub)
                    hub_evidence[hub] += 1

    hubs = set(square_hubs)
    for target in puzzle.targets:
        for square_hub in square_hubs:
            quotient = (target + square_hub // 2) // square_hub
            for partner in (quotient - 1, quotient, quotient + 1):
                if partner <= 1 or partner > puzzle.value_limit:
                    continue
                if abs(target - square_hub * partner) <= tolerance(target):
                    hubs.add(partner)
                    hub_evidence[square_hub] += 1
                    hub_evidence[partner] += 1

    # Bound pair enumeration before its quadratic product scan. The evidence
    # score rewards values repeatedly linked to actual targets by square or
    # quotient identities.
    ordered_hubs = sorted(
        hubs,
        key=lambda hub: (
            -hub_evidence[hub],
            hub not in square_hubs,
            hub.bit_length(),
            hub,
        ),
    )[:hub_limit]
    all_routes: list[ProductRoute] = []
    for target in puzzle.targets:
        for left_index, left_hub in enumerate(ordered_hubs):
            for right_hub in ordered_hubs[left_index:]:
                product = left_hub * right_hub
                if product > puzzle.value_limit:
                    continue
                nearest_multiplier = (target + product // 2) // product
                for multiplier in {
                    nearest_multiplier - 1,
                    nearest_multiplier,
                    nearest_multiplier + 1,
                }:
                    if not 1 <= multiplier <= multiplier_limit:
                        continue
                    scaled_product = multiplier * product
                    if scaled_product > puzzle.value_limit:
                        continue
                    residual = target - scaled_product
                    if (
                        abs(residual) <= tolerance(target)
                        and abs(residual) <= puzzle.value_limit
                    ):
                        route = ProductRoute(
                            target,
                            left_hub,
                            right_hub,
                            multiplier,
                            residual,
                        )
                        all_routes.append(route)
    unique_routes = set(all_routes)
    pair_support = Counter(
        (route.left_hub, route.right_hub, route.multiplier)
        for route in unique_routes
    )
    routes_by_target: dict[int, list[ProductRoute]] = defaultdict(list)
    for route in unique_routes:
        routes_by_target[route.target].append(route)

    selected_routes = [
        route
        for target_routes in routes_by_target.values()
        for route in sorted(
            target_routes,
            key=lambda route: (
                -pair_support[
                    (route.left_hub, route.right_hub, route.multiplier)
                ],
                -hub_evidence[route.left_hub] - hub_evidence[route.right_hub],
                abs(route.residual),
                route.multiplier.bit_length(),
                route.left_hub.bit_length() + route.right_hub.bit_length(),
                route.left_hub,
                route.right_hub,
            ),
        )[:routes_per_target]
    ]
    return tuple(
        sorted(
            selected_routes,
            key=lambda route: (
                route.target,
                route.multiplier,
                route.left_hub,
                route.right_hub,
                route.residual,
            ),
        )
    )


def synthesize_product_candidate(
    puzzle: Puzzle,
    incumbent: Iterable[Instruction],
    routes: Iterable[ProductRoute],
    *,
    milp_time_limit: float = 1.0,
) -> list[Instruction]:
    """Add locally generated hub and residual expressions, then select a DAG."""
    incumbent_program = list(incumbent)
    routes = tuple(routes)
    if not routes:
        return incumbent_program
    simulate(puzzle, incumbent_program)

    helper_values = {
        value
        for route in routes
        for value in (
            route.left_hub,
            route.right_hub,
            route.multiplier,
            abs(route.residual),
        )
        if value > 0
    }
    source_programs = [incumbent_program]
    for value in sorted(helper_values.difference(puzzle.starting_values)):
        helper_puzzle = Puzzle(
            f"{puzzle.puzzle_id}-structure-{value}",
            puzzle.starting_values,
            (value,),
            puzzle.value_limit,
            puzzle.registers,
        )
        helper_program = BinaryConstructionSolver().solve(
            helper_puzzle,
            use_shallow=False,
        )
        simulate(helper_puzzle, helper_program)
        source_programs.append(helper_program)

    nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
        puzzle,
        source_programs,
    )

    def ensure_node(value: int, producer: _ValueProducer) -> int:
        node_id = value_to_node.get(value)
        if node_id is not None:
            if nodes[node_id].operator is not None:
                options = producers.setdefault(node_id, [])
                if producer not in options:
                    options.append(producer)
            return node_id
        node_id = len(nodes)
        nodes.append(
            _ValueNode(value, producer.operator, producer.left, producer.right)
        )
        value_to_node[value] = node_id
        producers[node_id] = [producer]
        return node_id

    for route in routes:
        left_node = value_to_node[route.left_hub]
        right_node = value_to_node[route.right_hub]
        product_node = ensure_node(
            route.left_hub * route.right_hub,
            _ValueProducer("*", left_node, right_node),
        )
        if route.multiplier == 1:
            scaled_node = product_node
        else:
            scaled_node = ensure_node(
                route.multiplier * route.left_hub * route.right_hub,
                _ValueProducer("*", product_node, value_to_node[route.multiplier]),
            )
        if route.residual == 0:
            continue
        target_node = value_to_node[route.target]
        residual_node = value_to_node[abs(route.residual)]
        producer = _ValueProducer(
            "+" if route.residual > 0 else "-",
            scaled_node,
            residual_node,
        )
        options = producers.setdefault(target_node, [])
        if producer in options:
            options.remove(producer)
        options.insert(1 if options else 0, producer)

    original_result = simulate(puzzle, incumbent_program)
    try:
        milp_candidate = ValueDagCompactor._optimize_candidate_graph_milp(
            puzzle,
            nodes,
            value_to_node,
            producers,
            incumbent_program,
            original_result,
            False,
            milp_time_limit,
        )
    except RuntimeError:
        milp_candidate = incumbent_program
    if len(milp_candidate) < len(incumbent_program):
        return milp_candidate
    return ValueDagCompactor._optimize_candidate_graph(
        puzzle,
        nodes,
        value_to_node,
        producers,
        incumbent_program,
        original_result,
        False,
    )


def synthesize_scaled_difference_candidate(
    puzzle: Puzzle,
    incumbent: Iterable[Instruction],
    routes: Iterable[ScaledDifferenceRoute],
) -> list[Instruction]:
    """Add target-derived scaled-difference recipes and select a valid DAG."""
    incumbent_program = list(incumbent)
    routes = tuple(routes)
    if not routes:
        return incumbent_program
    original_result = simulate(puzzle, incumbent_program)

    known_values = set(puzzle.starting_values).union(puzzle.targets)
    helper_values = {
        value
        for route in routes
        for value in (route.scale, abs(route.residual))
        if value > 0 and value not in known_values
    }
    source_programs = [incumbent_program]
    for value in sorted(helper_values):
        helper_puzzle = Puzzle(
            f"{puzzle.puzzle_id}-difference-{value}",
            puzzle.starting_values,
            (value,),
            puzzle.value_limit,
            puzzle.registers,
        )
        helper_program = BinaryConstructionSolver().solve(
            helper_puzzle,
            use_shallow=False,
        )
        simulate(helper_puzzle, helper_program)
        source_programs.append(helper_program)

    nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
        puzzle,
        source_programs,
    )

    def ensure_node(value: int, producer: _ValueProducer) -> int:
        node_id = value_to_node.get(value)
        if node_id is not None:
            if nodes[node_id].operator is not None:
                options = producers.setdefault(node_id, [])
                if producer not in options:
                    options.append(producer)
            return node_id
        node_id = len(nodes)
        nodes.append(_ValueNode(value, producer.operator, producer.left, producer.right))
        value_to_node[value] = node_id
        producers[node_id] = [producer]
        return node_id

    for route in routes:
        left_node = value_to_node[route.left]
        right_node = value_to_node[route.right]
        difference = route.left - route.right
        difference_node = ensure_node(
            difference,
            _ValueProducer("-", left_node, right_node),
        )
        scaled_difference = route.scale * difference
        if route.scale == 1:
            scaled_node = difference_node
        else:
            scaled_node = ensure_node(
                scaled_difference,
                _ValueProducer("*", difference_node, value_to_node[route.scale]),
            )

        expected = route.target - route.residual
        anchor_node = value_to_node[route.anchor]
        expected_node = ensure_node(
            expected,
            _ValueProducer(
                "+" if route.direction > 0 else "-",
                anchor_node,
                scaled_node,
            ),
        )
        target_node = value_to_node[route.target]
        target_producer = _ValueProducer(
            "+" if route.residual > 0 else "-",
            expected_node,
            value_to_node[abs(route.residual)] if route.residual else expected_node,
        )
        if route.residual == 0:
            target_producer = _ValueProducer(
                "+" if route.direction > 0 else "-",
                anchor_node,
                scaled_node,
            )
        options = producers.setdefault(target_node, [])
        if target_producer in options:
            options.remove(target_producer)
        options.insert(1 if options else 0, target_producer)

    candidate = ValueDagCompactor._optimize_candidate_graph(
        puzzle,
        nodes,
        value_to_node,
        producers,
        incumbent_program,
        original_result,
        False,
        producer_search_limit=min(8, max(4, len(routes))),
    )
    simulate(puzzle, candidate)
    return candidate if len(candidate) < len(incumbent_program) else incumbent_program


def discover_product_sum_routes(
    puzzle: Puzzle,
    *,
    residual_limit: int = 256,
    hub_limit: int = 24,
    routes_per_target: int = 8,
) -> tuple[ProductSumRoute, ...]:
    """Find target decompositions using two products of target-derived hubs."""
    if residual_limit < 0 or hub_limit < 1 or routes_per_target < 1:
        raise ValueError("Search limits must be positive, except residual_limit may be zero")

    one_product_routes = discover_product_routes(
        puzzle,
        residual_limit=residual_limit,
        hub_limit=hub_limit,
        routes_per_target=routes_per_target,
    )
    hubs = sorted(
        {
            hub
            for route in one_product_routes
            for hub in (route.left_hub, route.right_hub)
        }
    )
    products = sorted(
        {
            (left * right, left, right)
            for index, left in enumerate(hubs)
            for right in hubs[index:]
            if left * right <= puzzle.value_limit
        }
    )
    product_values = [item[0] for item in products]
    routes_by_target: dict[int, list[ProductSumRoute]] = defaultdict(list)
    for target in puzzle.targets:
        tolerance = min(residual_limit, max(8, isqrt(target) // 4))
        for first_value, first_left, first_right in products:
            # target = first + second + residual
            lower = bisect_left(product_values, target - first_value - tolerance)
            upper = bisect_right(product_values, target - first_value + tolerance)
            for second_value, second_left, second_right in products[lower:upper]:
                residual = target - first_value - second_value
                routes_by_target[target].append(
                    ProductSumRoute(
                        target,
                        first_left,
                        first_right,
                        second_left,
                        second_right,
                        False,
                        residual,
                    )
                )

            # target = first - second + residual; keep the difference positive.
            lower = bisect_left(product_values, first_value - target - tolerance)
            upper = bisect_right(product_values, first_value - target + tolerance)
            for second_value, second_left, second_right in products[lower:upper]:
                if first_value <= second_value:
                    continue
                residual = target - first_value + second_value
                routes_by_target[target].append(
                    ProductSumRoute(
                        target,
                        first_left,
                        first_right,
                        second_left,
                        second_right,
                        True,
                        residual,
                    )
                )

    all_routes = {
        route
        for target_routes in routes_by_target.values()
        for route in target_routes
        if abs(route.residual) <= min(
            residual_limit,
            puzzle.value_limit,
            max(8, isqrt(route.target) // 4),
        )
        and 0 < route.target - route.residual <= puzzle.value_limit
    }
    support = Counter(
        (
            route.first_left,
            route.first_right,
            route.second_left,
            route.second_right,
            route.subtract_second,
        )
        for route in all_routes
    )
    by_target: dict[int, list[ProductSumRoute]] = defaultdict(list)
    for route in all_routes:
        by_target[route.target].append(route)
    selected = [
        route
        for candidates in by_target.values()
        for route in sorted(
            candidates,
            key=lambda route: (
                -support[(
                    route.first_left,
                    route.first_right,
                    route.second_left,
                    route.second_right,
                    route.subtract_second,
                )],
                abs(route.residual),
                route.first_left.bit_length()
                + route.first_right.bit_length()
                + route.second_left.bit_length()
                + route.second_right.bit_length(),
                route.first_left,
                route.first_right,
                route.second_left,
                route.second_right,
                route.subtract_second,
            ),
        )[:routes_per_target]
    ]
    return tuple(
        sorted(
            selected,
            key=lambda route: (
                route.target,
                route.first_left,
                route.first_right,
                route.second_left,
                route.second_right,
                route.subtract_second,
                route.residual,
            ),
        )
    )


def synthesize_product_sum_candidate(
    puzzle: Puzzle,
    incumbent: Iterable[Instruction],
    routes: Iterable[ProductSumRoute],
    *,
    milp_time_limit: float = 1.0,
) -> list[Instruction]:
    """Synthesize shared two-product routes and retain only replayed gains."""
    incumbent_program = list(incumbent)
    routes = tuple(routes)
    if not routes:
        return incumbent_program
    simulate(puzzle, incumbent_program)

    helper_values = {
        value
        for route in routes
        for value in (
            route.first_left,
            route.first_right,
            route.second_left,
            route.second_right,
            abs(route.residual),
        )
        if value > 0
    }
    source_programs = [incumbent_program]
    for value in sorted(helper_values.difference(puzzle.starting_values)):
        helper_puzzle = Puzzle(
            f"{puzzle.puzzle_id}-sum-structure-{value}",
            puzzle.starting_values,
            (value,),
            puzzle.value_limit,
            puzzle.registers,
        )
        helper_program = BinaryConstructionSolver().solve(
            helper_puzzle,
            use_shallow=False,
        )
        simulate(helper_puzzle, helper_program)
        source_programs.append(helper_program)

    nodes, value_to_node, producers = ValueDagCompactor._build_candidate_graph(
        puzzle,
        source_programs,
    )

    def ensure_product(left: int, right: int) -> int:
        left_node, right_node = value_to_node[left], value_to_node[right]
        product = left * right
        node_id = value_to_node.get(product)
        producer = _ValueProducer("*", left_node, right_node)
        if node_id is None:
            node_id = len(nodes)
            nodes.append(_ValueNode(product, producer.operator, left_node, right_node))
            value_to_node[product] = node_id
            producers[node_id] = [producer]
        elif nodes[node_id].operator is not None:
            options = producers.setdefault(node_id, [])
            if producer not in options:
                options.append(producer)
        return node_id

    for route in routes:
        first_node = ensure_product(route.first_left, route.first_right)
        second_node = ensure_product(route.second_left, route.second_right)
        first_value = route.first_left * route.first_right
        second_value = route.second_left * route.second_right
        combined_value = first_value - second_value if route.subtract_second else first_value + second_value
        if not 0 < combined_value <= puzzle.value_limit:
            continue
        combined_operator = "-" if route.subtract_second else "+"
        combined_node = value_to_node.get(combined_value)
        combined_producer = _ValueProducer(combined_operator, first_node, second_node)
        if combined_node is None:
            combined_node = len(nodes)
            nodes.append(
                _ValueNode(
                    combined_value,
                    combined_producer.operator,
                    combined_producer.left,
                    combined_producer.right,
                )
            )
            value_to_node[combined_value] = combined_node
            producers[combined_node] = [combined_producer]
        elif nodes[combined_node].operator is not None:
            options = producers.setdefault(combined_node, [])
            if combined_producer not in options:
                options.append(combined_producer)

        if route.residual:
            target_node = value_to_node[route.target]
            residual_node = value_to_node[abs(route.residual)]
            producer = _ValueProducer(
                "+" if route.residual > 0 else "-",
                combined_node,
                residual_node,
            )
            options = producers.setdefault(target_node, [])
            if producer in options:
                options.remove(producer)
            options.insert(1 if options else 0, producer)
        elif combined_value != route.target:
            raise AssertionError("Zero-residual route must equal its target")

    original_result = simulate(puzzle, incumbent_program)
    try:
        candidate = ValueDagCompactor._optimize_candidate_graph_milp(
            puzzle,
            nodes,
            value_to_node,
            producers,
            incumbent_program,
            original_result,
            False,
            milp_time_limit,
        )
    except RuntimeError:
        candidate = incumbent_program
    if len(candidate) < len(incumbent_program):
        return candidate
    return ValueDagCompactor._optimize_candidate_graph(
        puzzle,
        nodes,
        value_to_node,
        producers,
        incumbent_program,
        original_result,
        False,
    )
