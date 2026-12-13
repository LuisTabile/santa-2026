"""Deterministic solver with reusable register values and factored constructions."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from math import gcd, isfinite, isqrt

from .models import Instruction, Puzzle
from .optimizer import DeadCodeEliminator, ValueDagCompactor
from .simulator import ProgramError, simulate


@dataclass(frozen=True, slots=True)
class _Construction:
    """An encoded value followed by optional multiplication and offset operations."""

    estimated_cost: int
    operand: int
    factor: int | None = None
    offset: int | None = None
    offset_operator: str | None = None
    encoding: str = "binary"
    factor_encoding: str = "binary"
    factor_expression: "_Expression | None" = None
    expression: "_Expression | None" = None
    offset_expression: "_Expression | None" = None


@dataclass(frozen=True, slots=True)
class _Expression:
    """A shallow arithmetic expression over values already held in registers."""

    value: int
    operator: str | None = None
    left: "_Expression | None" = None
    right: "_Expression | None" = None
    cost: int = 0


@dataclass(frozen=True, slots=True)
class _ReverseStep:
    """One arithmetic operation viewed backward from a target value."""

    result: int
    predecessor: int
    operator: str
    left: int
    right: int
    anchor: _Expression


_SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
_FACTOR_CANDIDATES = tuple(range(2, 258))
_MILLER_RABIN_BASES_64 = (2, 325, 9_375, 28_178, 450_775, 9_780_504, 1_795_265_022)
_RADIX_BASES = tuple(range(2, 257)) + (320, 384, 512, 1024)
_BASE_INTEGER_ENCODINGS = ("binary", "signed", "wnaf3", "wnaf4")


def _is_prime_64(value: int) -> bool:
    """Return whether a positive integer below 2**64 is prime."""
    if value < 2:
        return False
    for prime in _SMALL_PRIMES:
        if value == prime:
            return True
        if value % prime == 0:
            return False

    odd_part = value - 1
    powers_of_two = 0
    while odd_part % 2 == 0:
        powers_of_two += 1
        odd_part //= 2

    for base in _MILLER_RABIN_BASES_64:
        if base % value == 0:
            continue
        witness = pow(base, odd_part, value)
        if witness in (1, value - 1):
            continue
        for _ in range(powers_of_two - 1):
            witness = witness * witness % value
            if witness == value - 1:
                break
        else:
            return False
    return True


def _pollard_rho_factor(value: int) -> int:
    """Find a nontrivial factor using deterministic Pollard rho restarts."""
    if value % 2 == 0:
        return 2
    if value % 3 == 0:
        return 3

    constant = 1
    while True:
        tortoise = hare = 2
        divisor = 1
        while divisor == 1:
            tortoise = (tortoise * tortoise + constant) % value
            hare = (hare * hare + constant) % value
            hare = (hare * hare + constant) % value
            divisor = gcd(abs(tortoise - hare), value)
        if divisor != value:
            return divisor
        constant += 1


def _prime_factorization(value: int) -> tuple[int, ...]:
    """Return prime factors with multiplicity for a positive 64-bit integer."""
    if value >= 1 << 64:
        raise ValueError("Pollard rho factorization supports values below 2**64")
    if value <= 1:
        return ()
    factors: list[int] = []
    pending = [value]
    while pending:
        candidate = pending.pop()
        if candidate == 1:
            continue
        if _is_prime_64(candidate):
            factors.append(candidate)
        else:
            factor = _pollard_rho_factor(candidate)
            pending.extend((factor, candidate // factor))
    return tuple(sorted(factors))


class BinaryConstructionSolver:
    """Build targets with cached binary prefixes and short factored expressions.

    For each target, the solver compares a direct binary construction with forms
    such as ``known * binary_operand``, ``known * binary_operand + known``, and
    ``known * binary_operand - known``. Computed values are retained in registers
    and reused while space remains. An optional persistent expression closure
    expands constructions from values protected across targets. This is a
    deterministic heuristic, not an optimal addition-chain solver.
    """

    def __init__(
        self,
        *,
        reverse_depth: int = 5,
        reverse_beam_width: int = 32,
        initial_expression_cost: int = 3,
        persistent_expression_cost: int = 1,
        expression_factor_search: bool = False,
        expression_factor_offsets: bool = False,
        expression_factor_expression_offsets: bool = False,
        preserve_future_values: bool = False,
        include_starting_value_radices: bool = True,
        include_reverse_expression_anchors: bool = False,
        reverse_anchor_limit: int = 128,
        factor_divisor_limit: int = 128,
    ) -> None:
        """Configure bounded reverse search, value dictionaries, and radix choices."""
        if (
            reverse_depth < 1
            or reverse_beam_width < 1
            or initial_expression_cost < 1
            or persistent_expression_cost < 1
            or reverse_anchor_limit < 1
            or factor_divisor_limit < 1
            or not isinstance(expression_factor_search, bool)
            or not isinstance(expression_factor_offsets, bool)
            or not isinstance(expression_factor_expression_offsets, bool)
            or not isinstance(include_starting_value_radices, bool)
            or not isinstance(include_reverse_expression_anchors, bool)
        ):
            raise ValueError(
                "Search limits and expression costs must be positive; feature flags must be boolean"
            )
        self._reverse_depth = reverse_depth
        self._reverse_beam_width = reverse_beam_width
        self._initial_expression_cost = initial_expression_cost
        self._persistent_expression_cost = persistent_expression_cost
        self._expression_factor_search = expression_factor_search
        self._expression_factor_offsets = expression_factor_offsets
        self._expression_factor_expression_offsets = (
            expression_factor_expression_offsets
        )
        if expression_factor_offsets and not expression_factor_search:
            raise ValueError("expression factor offsets require expression factor search")
        if expression_factor_expression_offsets and not expression_factor_search:
            raise ValueError(
                "expression-valued offsets require expression factor search"
            )
        self._preserve_future_values = preserve_future_values
        self._include_starting_value_radices = include_starting_value_radices
        self._include_reverse_expression_anchors = include_reverse_expression_anchors
        self._reverse_anchor_limit = reverse_anchor_limit
        self._factor_divisor_limit = factor_divisor_limit

    def solve(
        self,
        puzzle: Puzzle,
        target_order: tuple[int, ...] | None = None,
        use_shallow: bool = False,
        seed_limit: int = 0,
        shared_factor_limit: int = 0,
        shared_expression_factor_limit: int = 0,
        dynamic_order: bool = False,
        dynamic_reuse_weight: float = 0.0,
    ) -> list[Instruction]:
        """Return a legal program that covers all targets in ``puzzle``.

        ``target_order`` changes only the order in which required targets are
        constructed. It must contain exactly the puzzle's targets; the resulting
        instruction sequence is still checked by the reference simulator.
        """
        ordered_targets = puzzle.targets if target_order is None else target_order
        if len(ordered_targets) != len(puzzle.targets) or set(ordered_targets) != set(
            puzzle.targets
        ):
            raise ValueError("target_order must contain every puzzle target exactly once")
        try:
            valid_reuse_weight = (
                not isinstance(dynamic_reuse_weight, bool)
                and isinstance(dynamic_reuse_weight, (int, float))
                and isfinite(float(dynamic_reuse_weight))
                and dynamic_reuse_weight >= 0
            )
        except OverflowError:
            valid_reuse_weight = False
        if not valid_reuse_weight:
            raise ValueError("dynamic_reuse_weight must be a finite nonnegative number")
        if dynamic_reuse_weight and not dynamic_order:
            raise ValueError("dynamic_reuse_weight requires dynamic_order")
        self._registers: list[int | None] = list(puzzle.starting_values) + [
            None
        ] * (puzzle.registers - len(puzzle.starting_values))
        self._last_used = [0] * puzzle.registers
        self._clock = 1
        self._instructions: list[Instruction] = []
        self._reserved_values: set[int] = set()
        self._persistent_values: set[int] = set()
        self._value_limit = puzzle.value_limit
        self._factorization_cache: dict[int, tuple[int, ...]] = {}
        self._encoding_cost_cache: dict[int, tuple[int, str]] = {}
        radix_bases = set(_RADIX_BASES)
        if self._include_starting_value_radices:
            radix_bases.update(value for value in puzzle.starting_values if value > 1)
        self._integer_encodings = _BASE_INTEGER_ENCODINGS + tuple(
            f"{prefix}{base}"
            for base in sorted(radix_bases)
            for prefix in ("radix", "sradix")
        )
        self._future_use_counts: Counter[int] = Counter()
        if use_shallow:
            self._start_anchor_expressions = self._build_value_expressions(
                puzzle.starting_values,
                max_cost=self._initial_expression_cost,
            )
            self._persistent_values.update(puzzle.starting_values)
        else:
            self._start_anchor_expressions = {}

        one_index = next(
            (index for index, value in enumerate(self._registers) if value == 1), None
        )
        self._one_index = one_index
        if one_index is not None:
            self._touch(one_index)
        available_seed_limit = puzzle.registers - len(puzzle.starting_values) - 2
        if seed_limit < 0 or (
            seed_limit and seed_limit > min(available_seed_limit, puzzle.value_limit)
        ):
            raise ValueError("seed_limit must leave at least two registers for working values")
        if seed_limit:
            self._seed_small_constants(seed_limit)
        if shared_factor_limit < 0:
            raise ValueError("shared_factor_limit must be nonnegative")
        if shared_expression_factor_limit < 0:
            raise ValueError("shared_expression_factor_limit must be nonnegative")
        if shared_expression_factor_limit and not use_shallow:
            raise ValueError("shared expression factors require shallow expressions")
        if self._expression_factor_expression_offsets and not use_shallow:
            raise ValueError("expression-valued offsets require shallow expressions")
        if shared_expression_factor_limit:
            self._seed_shared_expression_factors(
                ordered_targets,
                shared_expression_factor_limit,
            )
        if shared_factor_limit:
            self._seed_shared_target_factors(ordered_targets, shared_factor_limit)
        self._persistent_expressions: dict[int, _Expression] = {}
        if use_shallow and self._persistent_expression_cost > 1:
            persistent_values = {
                value
                for value in self._registers
                if value is not None and value in self._persistent_values
            }
            self._persistent_expressions = self._build_value_expressions(
                persistent_values,
                max_cost=self._persistent_expression_cost,
            )
        target_prefix_counts = {
            target: self._future_prefix_use_counts((target,), self._value_limit)
            for target in ordered_targets
        } if self._preserve_future_values and dynamic_order else {}
        remaining_future_counts: Counter[int] = Counter()
        if dynamic_order and self._preserve_future_values:
            for counts in target_prefix_counts.values():
                remaining_future_counts.update(counts)
        if self._preserve_future_values:
            self._future_use_counts_by_target = (
                []
                if dynamic_order
                else self._build_future_use_counts(ordered_targets)
            )
        else:
            self._future_use_counts_by_target = []

        remaining_targets = list(ordered_targets)
        target_index = 0
        while remaining_targets:
            if dynamic_order:
                self._encoding_cost_cache.clear()
                target_costs = {
                    value: self._estimate_dynamic_target_cost(value)
                    for value in remaining_targets
                }
                reuse_credits = (
                    self._dynamic_reuse_credits(remaining_targets, target_costs)
                    if dynamic_reuse_weight
                    else {}
                )
                target = min(
                    remaining_targets,
                    key=lambda value: (
                        target_costs[value]
                        - dynamic_reuse_weight
                        * reuse_credits.get(value, 0),
                        target_costs[value],
                        value,
                    ),
                )
                remaining_targets.remove(target)
                if self._preserve_future_values:
                    remaining_future_counts.subtract(target_prefix_counts[target])
                    remaining_future_counts += Counter()
                    self._future_use_counts = remaining_future_counts.copy()
            else:
                target = remaining_targets.pop(0)
            if self._preserve_future_values:
                if not dynamic_order:
                    self._future_use_counts = self._future_use_counts_by_target[target_index]
            target_index += 1
            if self._find(target) is not None:
                continue
            self._encoding_cost_cache.clear()
            construction = self._choose_construction(target)
            expression = None
            if use_shallow:
                expression_pool = self._shallow_expression_pool()
                expression = self._choose_shallow_expression(target, expression_pool)
                best_cost = (
                    expression.cost if expression is not None else construction.estimated_cost
                )
                if best_cost > 3:
                    reverse_expression = self._find_anchor_chain(
                        target,
                        expression_pool,
                        max_depth=self._reverse_depth,
                        beam_width=self._reverse_beam_width,
                        max_cost=construction.estimated_cost,
                    )
                    if reverse_expression is not None and (
                        expression is None or reverse_expression.cost < expression.cost
                    ):
                        expression = reverse_expression
            if expression is not None and expression.cost <= construction.estimated_cost:
                construction = _Construction(
                    expression.cost,
                    target,
                    expression=expression,
                )
            self._reserved_values = {
                value
                for value in (construction.operand, construction.factor, construction.offset)
                if value is not None
            }
            if construction.factor_expression is not None:
                self._reserved_values.update(
                    self._expression_leaves(construction.factor_expression)
                )
            if construction.offset_expression is not None:
                self._reserved_values.update(
                    self._expression_leaves(construction.offset_expression)
                )
            if construction.expression is not None:
                base_reserved_values = self._reserved_values.copy()
                saved_registers = self._registers.copy()
                saved_last_used = self._last_used.copy()
                saved_clock = self._clock
                saved_instructions = self._instructions.copy()
                self._reserved_values = self._expression_leaves(
                    construction.expression
                )
                operand_index = self._emit_expression(construction.expression)
                if self._registers[operand_index] != target:
                    raise AssertionError("Selected shallow expression missed its target")
                emitted_cost = len(self._instructions) - len(saved_instructions)
                self._reserved_values.clear()
                if emitted_cost <= construction.estimated_cost:
                    continue
                self._registers = saved_registers
                self._last_used = saved_last_used
                self._clock = saved_clock
                self._instructions = saved_instructions
                self._reserved_values = base_reserved_values
            operand_index = self._ensure_binary(construction.operand, construction.encoding)
            if construction.factor is not None:
                factor_index = self._find(construction.factor)
                if factor_index is None:
                    if construction.factor_expression is not None:
                        factor_index = self._emit_expression(construction.factor_expression)
                        if self._registers[factor_index] != construction.factor:
                            raise AssertionError("Selected factor expression missed its value")
                    else:
                        factor_index = self._ensure_binary(
                            construction.factor,
                            construction.factor_encoding,
                        )
                product = construction.operand * construction.factor
                operand_index = self._write("*", operand_index, factor_index, product)
            if construction.offset is not None:
                offset_index = self._find(construction.offset)
                if offset_index is None and construction.offset_expression is not None:
                    self._reserved_values.add(self._registers[operand_index])
                    offset_index = self._emit_expression(construction.offset_expression)
                if offset_index is None:
                    raise AssertionError("A selected offset was evicted")
                operand_index = self._write(
                    construction.offset_operator,
                    operand_index,
                    offset_index,
                    target,
                )
            elif self._registers[operand_index] != target:
                raise AssertionError("Binary construction did not produce its target")
            self._reserved_values.clear()

        try:
            simulate(puzzle, self._instructions)
        except ProgramError as error:
            if not (use_shallow or seed_limit or shared_factor_limit):
                raise AssertionError("Unseeded construction failed simulator validation") from error
            fallback = BinaryConstructionSolver(
                reverse_depth=self._reverse_depth,
                reverse_beam_width=self._reverse_beam_width,
                initial_expression_cost=self._initial_expression_cost,
            ).solve(puzzle, target_order=ordered_targets)
            return fallback
        return self._instructions

    def _choose_construction(self, target: int) -> _Construction:
        known_values = sorted({value for value in self._registers if value is not None})
        direct_cost, direct_encoding = self._best_binary_encoding(target)
        best = _Construction(direct_cost, target, encoding=direct_encoding)

        for left in known_values:
            for right in known_values:
                if left + right == target:
                    best = self._prefer(
                        best,
                        _Construction(1, left, offset=right, offset_operator="+"),
                    )
                if left > right and left - right == target:
                    best = self._prefer(
                        best,
                        _Construction(1, left, offset=right, offset_operator="-"),
                    )
                if left * right == target:
                    best = self._prefer(
                        best,
                        _Construction(1, left, offset=right, offset_operator="*"),
                    )
                if right != 0 and left % right == 0 and left // right == target:
                    best = self._prefer(
                        best,
                        _Construction(1, left, offset=right, offset_operator="/"),
                    )

        for factor in known_values:
            if factor <= 1 or factor >= target:
                continue

            quotient, remainder = divmod(target, factor)
            if remainder == 0:
                quotient_cost, quotient_encoding = self._best_binary_encoding(quotient)
                best = self._prefer(
                    best,
                    _Construction(
                        quotient_cost + 1,
                        quotient,
                        factor=factor,
                        encoding=quotient_encoding,
                    ),
                )

            for offset in known_values:
                if offset == 0:
                    continue
                plus_numerator = target - offset
                if plus_numerator > 0 and plus_numerator % factor == 0:
                    quotient = plus_numerator // factor
                    quotient_cost, quotient_encoding = self._best_binary_encoding(quotient)
                    best = self._prefer(
                        best,
                        _Construction(
                            quotient_cost + 2,
                            quotient,
                            factor=factor,
                            offset=offset,
                            offset_operator="+",
                            encoding=quotient_encoding,
                        ),
                    )
                minus_numerator = target + offset
                if minus_numerator % factor == 0:
                    quotient = minus_numerator // factor
                    if quotient > 0 and target + offset <= self._value_limit:
                        quotient_cost, quotient_encoding = self._best_binary_encoding(quotient)
                        best = self._prefer(
                            best,
                            _Construction(
                                quotient_cost + 2,
                                quotient,
                                factor=factor,
                                offset=offset,
                                offset_operator="-",
                                encoding=quotient_encoding,
                            ),
                        )

        if self._expression_factor_search:
            available_workspace = sum(
                value is None or value not in self._persistent_values
                for value in self._registers
            )
            factor_expressions = (
                dict(self._start_anchor_expressions) if available_workspace >= 3 else {}
            )
            factor_expressions.update(
                {
                    value: expression
                    for value, expression in self._persistent_expressions.items()
                    if value not in factor_expressions
                    or expression.cost < factor_expressions[value].cost
                }
            )
            available_values = {
                value for value in self._registers if value is not None
            }
            offsets = tuple(sorted(value for value in available_values if value > 0))
            offset_expressions = tuple(
                expression
                for value, expression in factor_expressions.items()
                if self._expression_factor_expression_offsets
                and 0 < value < self._value_limit
                and expression.cost <= 2
                and value not in available_values
                and self._expression_leaves(expression) <= available_values
            )
            for factor, factor_expression in factor_expressions.items():
                if (
                    factor <= 1
                    or factor >= target
                    or self._find(factor) is not None
                ):
                    continue
                if not self._expression_leaves(factor_expression) <= available_values:
                    continue
                candidates: list[tuple[int, int | None, str | None, _Expression | None]] = []
                if target % factor == 0:
                    candidates.append((target // factor, None, None, None))
                if self._expression_factor_offsets:
                    for offset in offsets:
                        plus_numerator = target - offset
                        if plus_numerator > 0 and plus_numerator % factor == 0:
                            candidates.append(
                                (plus_numerator // factor, offset, "+", None)
                            )
                        minus_numerator = target + offset
                        if (
                            minus_numerator <= self._value_limit
                            and minus_numerator % factor == 0
                        ):
                            candidates.append(
                                (minus_numerator // factor, offset, "-", None)
                            )
                for offset_expression in offset_expressions:
                    offset = offset_expression.value
                    if offset == factor:
                        continue
                    plus_numerator = target - offset
                    if plus_numerator > 0 and plus_numerator % factor == 0:
                        candidates.append(
                            (
                                plus_numerator // factor,
                                offset,
                                "+",
                                offset_expression,
                            )
                        )
                    minus_numerator = target + offset
                    if (
                        minus_numerator <= self._value_limit
                        and minus_numerator % factor == 0
                    ):
                        candidates.append(
                            (
                                minus_numerator // factor,
                                offset,
                                "-",
                                offset_expression,
                            )
                        )

                for quotient, offset, offset_operator, offset_expression in candidates:
                    quotient_cost, quotient_encoding = self._best_binary_encoding(
                        quotient
                    )
                    estimated_cost = (
                        factor_expression.cost
                        + quotient_cost
                        + 1
                        + (offset_expression.cost if offset_expression else 0)
                        + (offset is not None)
                    )
                    if estimated_cost < best.estimated_cost:
                        best = _Construction(
                            estimated_cost,
                            quotient,
                            factor=factor,
                            offset=offset,
                            offset_operator=offset_operator,
                            encoding=quotient_encoding,
                            factor_expression=factor_expression,
                            offset_expression=offset_expression,
                        )

        for factor, quotient in self._factor_pairs(
            target, max_divisors=self._factor_divisor_limit
        ):
            factor_cost, factor_encoding = self._best_binary_encoding(factor)
            quotient_cost, quotient_encoding = self._best_binary_encoding(quotient)
            if factor_cost >= quotient_cost:
                operand, operand_encoding = factor, factor_encoding
                multiplier, multiplier_encoding = quotient, quotient_encoding
            else:
                operand, operand_encoding = quotient, quotient_encoding
                multiplier, multiplier_encoding = factor, factor_encoding
            best = self._prefer(
                best,
                _Construction(
                    factor_cost + quotient_cost + 1,
                    operand,
                    factor=multiplier,
                    encoding=operand_encoding,
                    factor_encoding=multiplier_encoding,
                ),
            )
        return best

    def _estimate_dynamic_target_cost(self, target: int) -> int:
        """Estimate marginal target cost cheaply for the dynamic schedule."""
        known_values = tuple(value for value in self._registers if value is not None)
        if target in known_values:
            return 0
        for left in known_values:
            for right in known_values:
                if (
                    left + right == target
                    or (left > right and left - right == target)
                    or left * right == target
                    or (right != 0 and left % right == 0 and left // right == target)
                ):
                    return 1
        return self._best_binary_encoding(target)[0]

    def _dynamic_reuse_credits(
        self,
        remaining_targets: list[int],
        current_costs: dict[int, int],
    ) -> dict[int, int]:
        """Estimate capped future savings from making each target available."""
        current_values = {
            value for value in self._registers if value is not None
        }
        target_set = set(remaining_targets)
        credits: dict[int, int] = {}
        for candidate in remaining_targets:
            if candidate in current_values:
                credits[candidate] = 0
                continue
            reachable: set[int] = set()
            for value in current_values | {candidate}:
                reachable.update(
                    self._pair_results(candidate, value, self._value_limit)
                )
            newly_reachable = reachable.intersection(target_set)
            newly_reachable.discard(candidate)
            # Targets with current one-step recipes already have an exact
            # marginal cost of one and receive no reuse credit.
            credit = sum(
                min(current_costs[target] - 1, 4)
                for target in newly_reachable
                if current_costs[target] > 1
            )
            credits[candidate] = credit
        return credits

    @staticmethod
    def _pair_results(left: int, right: int, value_limit: int) -> set[int]:
        """Return legal positive results of one operation on a value pair."""
        results = {left + right, left * right}
        if left > right:
            results.add(left - right)
        elif right > left:
            results.add(right - left)
        if right and left % right == 0:
            results.add(left // right)
        if left and right % left == 0:
            results.add(right // left)
        return {value for value in results if 0 < value <= value_limit}

    def _factor_pairs(
        self, value: int, *, max_divisors: int = 128
    ) -> tuple[tuple[int, int], ...]:
        """Return useful exact factor pairs from small divisors and full factorization."""
        candidates = self._factorization_cache.get(value)
        if candidates is None:
            small_divisors = {
                divisor
                for divisor in _FACTOR_CANDIDATES
                if divisor <= isqrt(value)
                if value % divisor == 0
            }
            prime_factors = _prime_factorization(value) if value < 1 << 64 else ()
            divisors = {1}
            for prime, exponent in sorted(Counter(prime_factors).items()):
                existing = tuple(divisors)
                power = 1
                for _ in range(exponent):
                    power *= prime
                    divisors.update(
                        divisor * power
                        for divisor in existing
                        if divisor * power <= isqrt(value)
                    )
            selected = sorted(small_divisors.union(divisors) - {1})[:max_divisors]
            selected_set = set(selected)
            selected_set.update(
                prime for prime in prime_factors if prime <= isqrt(value)
            )
            candidates = tuple(sorted(selected_set))
            self._factorization_cache[value] = candidates
        candidates = candidates[:max_divisors]
        return tuple((divisor, value // divisor) for divisor in candidates)

    def _seed_small_constants(self, limit: int) -> None:
        """Build and retain a compact consecutive integer basis for reuse."""
        self._persistent_values.update(
            value for value in self._registers if value is not None and value <= limit
        )
        for value in range(1, limit + 1):
            if self._find(value) is not None:
                self._persistent_values.add(value)
                continue
            if value == 1:
                seed_index = next(
                    index for index, register_value in enumerate(self._registers)
                    if register_value is not None
                )
                index = self._write("/", seed_index, seed_index, 1)
                self._one_index = index
            else:
                previous_index = self._find(value - 1)
                if previous_index is None or self._one_index is None:
                    raise AssertionError("Small-constant chain lost a required value")
                index = self._write("+", previous_index, self._one_index, value)
            self._persistent_values.add(value)

    def _seed_shared_target_factors(
        self, targets: tuple[int, ...], limit: int
    ) -> None:
        """Build useful common divisors before target synthesis when they amortize."""
        pairwise_factors = {
            gcd(left, right)
            for index, left in enumerate(targets)
            for right in targets[index + 1 :]
        }
        target_values = set(targets)
        candidates = [
            factor
            for factor in pairwise_factors
            if factor > 1
            and factor not in target_values
            and self._find(factor) is None
            and sum(target % factor == 0 for target in targets) >= 3
        ]

        for _ in range(limit):
            estimates: list[tuple[int, int, int, str, int]] = []
            for factor in candidates:
                factor_cost, factor_encoding = self._best_binary_encoding(factor)
                if factor_cost >= 10**9:
                    continue
                savings = 0
                for target in targets:
                    if target % factor:
                        continue
                    direct_cost = self._best_binary_encoding(target)[0]
                    quotient_cost = self._best_binary_encoding(target // factor)[0]
                    savings += max(0, direct_cost - quotient_cost - 1)
                net_saving = savings - factor_cost
                if net_saving > 0:
                    coverage = sum(target % factor == 0 for target in targets)
                    estimates.append(
                        (net_saving, coverage, factor, factor_encoding, savings)
                    )
            if not estimates:
                return

            _, _, factor, encoding, estimated_savings = max(estimates)
            snapshot = (
                self._registers.copy(),
                self._last_used.copy(),
                self._clock,
                self._instructions.copy(),
                self._reserved_values.copy(),
                self._persistent_values.copy(),
                self._encoding_cost_cache.copy(),
                self._one_index,
            )
            before = len(self._instructions)
            self._reserved_values.add(factor)
            self._ensure_binary(factor, encoding)
            self._reserved_values.discard(factor)
            actual_cost = len(self._instructions) - before
            if actual_cost >= estimated_savings:
                (
                    self._registers,
                    self._last_used,
                    self._clock,
                    self._instructions,
                    self._reserved_values,
                    self._persistent_values,
                    self._encoding_cost_cache,
                    self._one_index,
                ) = snapshot
                candidates.remove(factor)
                continue
            self._persistent_values.add(factor)
            self._encoding_cost_cache.clear()
            candidates.remove(factor)

    def _seed_shared_expression_factors(
        self, targets: tuple[int, ...], limit: int
    ) -> None:
        """Materialize cheap start expressions that reduce several target costs."""
        target_values = set(targets)
        candidates = {
            value: expression
            for value, expression in self._start_anchor_expressions.items()
            if value > 1
            and value not in target_values
            and expression.cost > 0
            and self._expression_leaves(expression)
            <= {item for item in self._registers if item is not None}
        }

        cost_cache: dict[int, int] = {}

        def encoding_cost(value: int) -> int:
            if value not in cost_cache:
                cost_cache[value] = self._best_binary_encoding(value)[0]
            return cost_cache[value]

        for _ in range(limit):
            largest_target = max(targets)
            known_values = {
                value for value in self._registers if value is not None
            }
            estimates: list[tuple[int, int, int, int, _Expression]] = []
            for factor, expression in candidates.items():
                if self._find(factor) is not None or factor >= largest_target:
                    continue
                consumers = [
                    target
                    for target in targets
                    if target > factor and target % factor == 0
                ]
                if len(consumers) < 2:
                    continue

                savings = 0
                for target in consumers:
                    savings += max(
                        0,
                        encoding_cost(target)
                        - encoding_cost(target // factor)
                        - 1,
                    )
                net_savings = savings - expression.cost
                if net_savings > 0:
                    estimates.append(
                        (net_savings, savings, len(consumers), factor, expression)
                    )
            if not estimates:
                return

            _, _, _, factor, expression = max(estimates)
            expression = candidates.pop(factor)
            self._reserved_values.add(factor)
            self._emit_expression(expression)
            self._reserved_values.discard(factor)
            self._persistent_values.add(factor)
            self._encoding_cost_cache.clear()

    def _shallow_expression_pool(self) -> dict[int, _Expression]:
        """Create a value map containing register leaves and one-step results."""
        expressions = self._build_value_expressions(
            value for value in self._registers if value is not None
        )
        for value, expression in self._persistent_expressions.items():
            current = expressions.get(value)
            if current is None or expression.cost < current.cost:
                expressions[value] = expression
        return expressions

    def _build_value_expressions(
        self, values: Iterable[int], *, max_cost: int = 1
    ) -> dict[int, _Expression]:
        """Map values to their cheapest expression up to a small operation budget."""
        expressions = {value: _Expression(value) for value in values}
        for cost in range(1, max_cost + 1):
            candidates = sorted(expressions.values(), key=lambda item: item.value)
            for index, left in enumerate(candidates):
                for right in candidates[index:]:
                    if left.cost + right.cost + 1 != cost:
                        continue
                    self._add_expression_nodes(expressions, "+", left, right, left.value + right.value)
                    self._add_expression_nodes(expressions, "*", left, right, left.value * right.value)
                    if left.value > right.value:
                        self._add_expression_nodes(expressions, "-", left, right, left.value - right.value)
                    elif right.value > left.value:
                        self._add_expression_nodes(expressions, "-", right, left, right.value - left.value)
                    if left.value % right.value == 0:
                        self._add_expression_nodes(expressions, "/", left, right, left.value // right.value)
                    if right.value % left.value == 0:
                        self._add_expression_nodes(expressions, "/", right, left, right.value // left.value)
        return expressions

    def _add_expression_nodes(
        self,
        expressions: dict[int, _Expression],
        operator: str,
        left: _Expression,
        right: _Expression,
        value: int,
    ) -> None:
        """Store an expression tree when it improves a value's operation cost."""
        cost = left.cost + right.cost + 1
        if value <= 0 or value > self._value_limit:
            return
        current = expressions.get(value)
        if current is not None and current.cost <= cost:
            return
        expressions[value] = _Expression(value, operator, left, right, cost)

    def _choose_shallow_expression(
        self, target: int, expressions: dict[int, _Expression]
    ) -> _Expression | None:
        """Find a target expression with at most one generated child per side.

        The first layer enumerates legal operations over the currently cached
        values. A second operation combines any two leaves or first-layer values
        to reach the target. This bounded arithmetic grammar can discover short
        products and quotients that a positional encoding would otherwise build
        digit by digit.
        """
        best: _Expression | None = None
        pool_values = sorted(expressions)
        for left_value in pool_values:
            candidates: list[tuple[str, int, int]] = []
            if target > left_value:
                candidates.append(("+", left_value, target - left_value))
            if left_value > target:
                candidates.append(("-", left_value, left_value - target))
            candidates.append(("-", target + left_value, left_value))
            if target % left_value == 0:
                candidates.append(("*", left_value, target // left_value))
            if left_value % target == 0:
                candidates.append(("/", left_value, left_value // target))
            if target * left_value <= self._value_limit:
                candidates.append(("/", target * left_value, left_value))

            for operator, first_value, right_value in candidates:
                left = expressions.get(first_value)
                right = expressions.get(right_value)
                if left is None or right is None:
                    continue
                if operator == "+" and first_value + right_value != target:
                    continue
                if operator == "-" and first_value - right_value != target:
                    continue
                if operator == "*" and first_value * right_value != target:
                    continue
                if operator == "/" and (
                    first_value % right_value or first_value // right_value != target
                ):
                    continue
                cost = left.cost + right.cost + 1
                if cost <= 1 or (best is not None and cost >= best.cost):
                    continue
                best = _Expression(target, operator, left, right, cost)
        return best

    def _find_anchor_chain(
        self,
        target: int,
        expressions: dict[int, _Expression],
        *,
        max_depth: int,
        beam_width: int,
        max_cost: int,
    ) -> _Expression | None:
        """Search backward from a target for a short chain ending in a register.

        Each reverse edge removes one legal operation whose other operand is a
        value currently held in a register. A narrow, deterministic beam limits
        the search while preserving candidate residues near the magnitude of
        available anchors.
        """
        anchor_expressions = {
            value: expression
            for value, expression in expressions.items()
            if expression.cost == 0
        }
        current_values = set(anchor_expressions)
        for expression in self._start_anchor_expressions.values():
            if expression.cost != 1:
                continue
            if not self._expression_leaves(expression) <= current_values:
                continue
            current = anchor_expressions.get(expression.value)
            if current is None or expression.cost < current.cost:
                anchor_expressions[expression.value] = expression
        if self._include_reverse_expression_anchors:
            expression_anchors = [
                expression
                for expression in expressions.values()
                if 0 < expression.cost <= self._persistent_expression_cost
                and expression.value not in anchor_expressions
                and self._expression_leaves(expression) <= current_values
            ]
            expression_anchors.sort(
                key=lambda expression: self._reverse_anchor_rank(target, expression)
            )
            anchor_expressions.update(
                (expression.value, expression)
                for expression in expression_anchors[: self._reverse_anchor_limit]
            )
        anchors = tuple(
            sorted(
                anchor_expressions.values(),
                key=lambda expression: (expression.cost, expression.value),
            )
        )
        if not anchors:
            return None
        frontier: list[tuple[int, tuple[_ReverseStep, ...]]] = [(target, ())]
        visited = {target}

        for depth in range(1, max_depth + 1):
            next_states: dict[int, tuple[_ReverseStep, ...]] = {}
            completed: list[_Expression] = []
            for value, path in frontier:
                for step in self._reverse_steps(value, anchors):
                    predecessor = step.predecessor
                    if predecessor in visited:
                        continue
                    candidate_path = path + (step,)
                    base = expressions.get(predecessor)
                    start_base = self._start_anchor_expressions.get(predecessor)
                    if base is None or (
                        start_base is not None
                        and start_base.cost < base.cost
                        and self._expression_leaves(start_base) <= current_values
                    ):
                        base = start_base
                    if base is not None:
                        if not self._expression_leaves(base) <= current_values:
                            continue
                        result = self._build_reverse_expression(base, candidate_path)
                        if result.cost < max_cost:
                            completed.append(result)
                        continue
                    next_states.setdefault(predecessor, candidate_path)

            if completed:
                return min(completed, key=lambda item: (item.cost, item.value))
            if not next_states:
                return None

            ranked = sorted(
                next_states.items(),
                key=lambda item: self._inverse_rank(
                    item[0], tuple(anchor.value for anchor in anchors)
                ),
            )[:beam_width]
            frontier = ranked
            visited.update(value for value, _ in ranked)
        return None

    def _reverse_anchor_rank(
        self, target: int, expression: _Expression
    ) -> tuple[int, int, int, int, int]:
        """Rank reusable expression anchors by the residuals they expose."""
        anchor = expression.value
        predecessors = []
        if target > anchor:
            predecessors.append(target - anchor)
        if target + anchor <= self._value_limit:
            predecessors.append(target + anchor)
        if anchor > target:
            predecessors.append(anchor - target)
        if target % anchor == 0:
            predecessors.append(target // anchor)
        product = target * anchor
        if product <= self._value_limit:
            predecessors.append(product)
        if anchor % target == 0:
            predecessors.append(anchor // target)
        residual = min(
            predecessors,
            key=lambda value: (value.bit_length(), value.bit_count(), value),
        )
        return (
            residual.bit_length(),
            residual.bit_count(),
            expression.cost,
            abs(target.bit_length() - anchor.bit_length()),
            anchor,
        )

    def _reverse_steps(
        self, value: int, anchors: tuple[_Expression, ...]
    ) -> list[_ReverseStep]:
        """Enumerate exact, positive predecessors using current register values."""
        steps: list[_ReverseStep] = []
        for anchor in anchors:
            anchor_value = anchor.value
            if value > anchor_value:
                steps.append(_ReverseStep(value, value - anchor_value, "+", value - anchor_value, anchor_value, anchor))
            steps.append(_ReverseStep(value, value + anchor_value, "-", value + anchor_value, anchor_value, anchor))
            if anchor_value > value:
                steps.append(_ReverseStep(value, anchor_value - value, "-", anchor_value, anchor_value - value, anchor))
            if value % anchor_value == 0:
                predecessor = value // anchor_value
                steps.append(_ReverseStep(value, predecessor, "*", predecessor, anchor_value, anchor))
            predecessor = value * anchor_value
            if predecessor <= self._value_limit:
                steps.append(_ReverseStep(value, predecessor, "/", predecessor, anchor_value, anchor))
            if anchor_value % value == 0:
                predecessor = anchor_value // value
                steps.append(_ReverseStep(value, predecessor, "/", anchor_value, predecessor, anchor))
        return [step for step in steps if 0 < step.predecessor <= self._value_limit]

    @staticmethod
    def _inverse_rank(value: int, anchors: tuple[int, ...]) -> tuple[float, int, int]:
        """Estimate whether a predecessor is easy to reach from an anchor."""
        value_bits = value.bit_length()
        magnitude_gap = min(abs(value_bits - anchor.bit_length()) for anchor in anchors)
        sparse_digit_penalty = min(value.bit_count(), 16) / 16
        return (magnitude_gap + sparse_digit_penalty, value_bits, value)

    @staticmethod
    def _build_reverse_expression(
        base: _Expression, path: tuple[_ReverseStep, ...]
    ) -> _Expression:
        """Restore the forward expression from its reverse operation path."""
        expression = base
        for step in reversed(path):
            if expression.value != step.predecessor:
                raise AssertionError("Reverse-search path is not contiguous")
            left = (
                expression
                if step.left == expression.value
                else step.anchor
                if step.left == step.anchor.value
                else _Expression(step.left)
            )
            right = (
                expression
                if step.right == expression.value
                else step.anchor
                if step.right == step.anchor.value
                else _Expression(step.right)
            )
            expression = _Expression(
                step.result,
                step.operator,
                left,
                right,
                left.cost + right.cost + 1,
            )
        return expression

    @staticmethod
    def _expression_leaves(expression: _Expression) -> set[int]:
        """Return register values that must remain available during emission."""
        if expression.operator is None:
            return {expression.value}
        leaves: set[int] = set()
        if expression.left is not None:
            leaves.update(BinaryConstructionSolver._expression_leaves(expression.left))
        if expression.right is not None:
            leaves.update(BinaryConstructionSolver._expression_leaves(expression.right))
        return leaves

    def _emit_expression(self, expression: _Expression) -> int:
        """Emit an expression tree while reusing leaves and prior results."""
        existing = self._find(expression.value)
        if existing is not None:
            return existing
        if expression.operator is None or expression.left is None or expression.right is None:
            raise AssertionError("Expression leaf was not present in a register")
        left_index = self._emit_expression(expression.left)
        right_index = self._emit_expression(expression.right)
        return self._write(
            expression.operator,
            left_index,
            right_index,
            expression.value,
        )

    @staticmethod
    def _prefer(current: _Construction, candidate: _Construction) -> _Construction:
        if candidate.estimated_cost < current.estimated_cost:
            return candidate
        return current

    def _best_binary_encoding(self, value: int) -> tuple[int, str]:
        """Choose the cheapest legal binary or windowed signed-digit encoding."""
        cached = self._encoding_cost_cache.get(value)
        if cached is not None:
            return cached
        candidates = (
            (self._binary_missing_count(value, encoding), encoding)
            for encoding in self._integer_encodings
        )
        result = min(candidates)
        self._encoding_cost_cache[value] = result
        return result

    def _binary_missing_count(self, value: int, encoding: str) -> int:
        """Estimate operations for an encoding, rejecting over-limit intermediates."""
        if value <= 0:
            return 10**9
        known = {register_value for register_value in self._registers if register_value is not None}
        if value in known:
            return 0
        if encoding.startswith(("radix", "sradix")):
            signed = encoding.startswith("sradix")
            prefix = "sradix" if signed else "radix"
            base = int(encoding.removeprefix(prefix))
            if self._value_limit < base:
                return 10**9
            results = self._radix_prefix_values(value, base, signed=signed)
            if any(result <= 0 or result > self._value_limit for result in results):
                return 10**9
            planned = set(known)
            missing = 0
            for result in results:
                if result not in planned:
                    missing += 1
                    planned.add(result)
            return missing
        results: list[int] = []
        if encoding.startswith("wnaf"):
            width = int(encoding.removeprefix("wnaf"))
            digits = _windowed_signed_binary_digits(value, width)
            magnitudes = sorted({abs(digit) for digit in digits if abs(digit) > 1})
            for magnitude in magnitudes:
                results.extend(self._encoded_prefix_values(magnitude, "binary"))
        results.extend(self._encoded_prefix_values(value, encoding))
        if any(result <= 0 or result > self._value_limit for result in results):
            return 10**9
        planned = set(known)
        missing = 0
        if 1 not in planned:
            missing += 1
            planned.add(1)
        for result in results:
            if result not in planned:
                missing += 1
                planned.add(result)
        return missing

    @staticmethod
    def _encoded_prefix_values(value: int, encoding: str) -> list[int]:
        """Return each accumulator value emitted by an integer representation."""
        accumulator = 1
        results: list[int] = []
        if encoding == "binary":
            digits = [int(bit) for bit in bin(value)[3:]]
        elif encoding == "signed":
            digits = _signed_binary_digits(value)[1:]
        elif encoding.startswith("wnaf"):
            width = int(encoding.removeprefix("wnaf"))
            digits = _windowed_signed_binary_digits(value, width)[1:]
        else:
            raise ValueError(f"Unknown integer encoding: {encoding}")
        for digit in digits:
            accumulator *= 2
            results.append(accumulator)
            if digit:
                accumulator += digit
                results.append(accumulator)
        return results

    @staticmethod
    def _radix_prefix_values(value: int, base: int, *, signed: bool = False) -> list[int]:
        """Return binary-built radix constants and Horner prefixes."""
        digits = BinaryConstructionSolver._radix_digits(value, base, signed=signed)
        results = [1]
        for constant in sorted({base, *(abs(digit) for digit in digits)}):
            if constant > 1:
                results.extend(BinaryConstructionSolver._encoded_prefix_values(constant, "binary"))
        accumulator = digits[0]
        for digit in digits[1:]:
            accumulator *= base
            results.append(accumulator)
            if digit:
                accumulator += digit
                results.append(accumulator)
        return results

    def _future_prefix_use_counts(
        self,
        targets: tuple[int, ...],
        value_limit: int,
    ) -> Counter[int]:
        """Count reusable positional intermediates requested by upcoming targets."""
        counts: Counter[int] = Counter()
        for target in targets:
            target_values: set[int] = set()
            for encoding in self._integer_encodings:
                if encoding.startswith(("radix", "sradix")):
                    signed = encoding.startswith("sradix")
                    prefix = "sradix" if signed else "radix"
                    base = int(encoding.removeprefix(prefix))
                    if base > value_limit:
                        continue
                    target_values.update(
                        BinaryConstructionSolver._radix_prefix_values(
                            target,
                            base,
                            signed=signed,
                        )
                    )
                    continue

                if encoding.startswith("wnaf"):
                    width = int(encoding.removeprefix("wnaf"))
                    digits = _windowed_signed_binary_digits(target, width)
                    for magnitude in {abs(digit) for digit in digits if abs(digit) > 1}:
                        target_values.update(
                            BinaryConstructionSolver._encoded_prefix_values(
                                magnitude,
                                "binary",
                            )
                        )
                target_values.update(
                    BinaryConstructionSolver._encoded_prefix_values(target, encoding)
                )
            counts.update(value for value in target_values if 0 < value <= value_limit)
        return counts

    def _build_future_use_counts(
        self,
        targets: tuple[int, ...],
    ) -> list[Counter[int]]:
        """Return suffix counts so the allocator can retain values needed soon."""
        suffix_counts: list[Counter[int]] = [Counter() for _ in range(len(targets) + 1)]
        for index in range(len(targets) - 1, -1, -1):
            suffix_counts[index] = suffix_counts[index + 1].copy()
            suffix_counts[index].update(
                self._future_prefix_use_counts((targets[index],), self._value_limit)
            )
        return suffix_counts[:-1]

    @staticmethod
    def _radix_digits(value: int, base: int, *, signed: bool = False) -> list[int]:
        """Return most-significant-first unsigned or balanced-radix digits."""
        digits: list[int] = []
        while value:
            value, digit = divmod(value, base)
            if signed and digit > base // 2:
                digit -= base
                value += 1
            digits.append(digit)
        return list(reversed(digits))

    def _ensure_binary(self, value: int, encoding: str) -> int:
        """Construct an integer from one, reusing cached prefixes when possible."""
        existing_index = self._find(value)
        if existing_index is not None:
            return existing_index
        if self._one_index is None:
            seed_index = next(
                index for index, register_value in enumerate(self._registers)
                if register_value is not None
            )
            self._one_index = self._write("/", seed_index, seed_index, 1)
        if encoding.startswith(("radix", "sradix")):
            signed = encoding.startswith("sradix")
            prefix = "sradix" if signed else "radix"
            base = int(encoding.removeprefix(prefix))
            digits = self._radix_digits(value, base, signed=signed)
            self._ensure_radix_constants(base, digits)
            accumulator = abs(digits[0])
            accumulator_index = self._find(accumulator)
            if accumulator_index is None:
                raise AssertionError("Radix digit is not present in the register basis")
            for digit in digits[1:]:
                product = accumulator * base
                product_index = self._find(product)
                if product_index is None:
                    base_index = self._find(base)
                    if base_index is None or product > self._value_limit:
                        raise ValueError(f"Radix-{base} intermediate exceeds value_limit")
                    product_index = self._write("*", accumulator_index, base_index, product)
                accumulator = product
                accumulator_index = product_index
                if digit:
                    result = accumulator + digit
                    result_index = self._find(result)
                    if result_index is None:
                        digit_index = self._find(abs(digit))
                        if (
                            digit_index is None
                            or result <= 0
                            or result > self._value_limit
                        ):
                            raise ValueError(f"Radix-{base} intermediate exceeds value_limit")
                        result_index = self._write(
                            "+" if digit > 0 else "-",
                            accumulator_index,
                            digit_index,
                            result,
                        )
                    accumulator = result
                    accumulator_index = result_index
            return accumulator_index
        if encoding == "binary":
            digits = [int(bit) for bit in bin(value)[2:]]
        elif encoding == "signed":
            digits = _signed_binary_digits(value)
        elif encoding.startswith("wnaf"):
            width = int(encoding.removeprefix("wnaf"))
            digits = _windowed_signed_binary_digits(value, width)
            magnitudes = sorted({abs(digit) for digit in digits if abs(digit) > 1})
            self._reserved_values.update(magnitudes)
            for magnitude in magnitudes:
                self._ensure_binary(magnitude, "binary")
        else:
            raise ValueError(f"Unknown integer encoding: {encoding}")
        accumulator = digits[0]
        accumulator_index = self._find(abs(accumulator))
        if accumulator_index is None:
            raise AssertionError("The leading signed digit was not prepared")
        for digit in digits[1:]:
            doubled = accumulator * 2
            doubled_index = self._find(doubled)
            if doubled_index is None:
                if doubled > self._value_limit:
                    raise ValueError("Selected integer encoding exceeds value_limit")
                doubled_index = self._write(
                    "+", accumulator_index, accumulator_index, doubled
                )
            accumulator_index = doubled_index
            accumulator = doubled
            self._touch(accumulator_index)

            if digit:
                adjusted = accumulator + digit
                adjusted_index = self._find(adjusted)
                if adjusted_index is None:
                    if adjusted <= 0 or adjusted > self._value_limit:
                        raise ValueError("Selected integer encoding exceeds value_limit")
                    incremented_index = self._write(
                        "+" if digit > 0 else "-",
                        accumulator_index,
                        self._find(abs(digit)),
                        adjusted,
                    )
                    adjusted_index = incremented_index
                accumulator_index = adjusted_index
                accumulator = adjusted
                self._touch(accumulator_index)
        return accumulator_index

    def _ensure_radix_constants(self, base: int, digits: list[int]) -> None:
        """Build and preserve only the base and digit values used by this target."""
        required = {1, base, *(abs(digit) for digit in digits if digit)}
        self._reserved_values.update(required)
        for value in sorted(required):
            if self._find(value) is None:
                self._ensure_binary(value, "binary")
        self._persistent_values.update(required)

    def _find(self, value: int | None) -> int | None:
        if value is None:
            return None
        for index, register_value in enumerate(self._registers):
            if register_value == value:
                self._touch(index)
                return index
        return None

    def _write(self, operator: str, source_a: int, source_b: int, result: int) -> int:
        """Append one instruction and store its result in an evictable register."""
        protected = {self._one_index} if hasattr(self, "_one_index") else set()
        protected.update((source_a, source_b))
        protected.update(
            index
            for index, value in enumerate(self._registers)
            if value in self._persistent_values
        )
        protected.update(
            index
            for index, value in enumerate(self._registers)
            if value in self._reserved_values
        )
        destination = next(
            (index for index, value in enumerate(self._registers) if value is None), None
        )
        if destination is None:
            candidates = [index for index in range(len(self._registers)) if index not in protected]
            if not candidates:
                non_evictable = {self._one_index}
                non_evictable.update(
                    index
                    for index, value in enumerate(self._registers)
                    if value in self._reserved_values
                )
                candidates = [
                    index for index in range(len(self._registers))
                    if index not in non_evictable
                ]
            if not candidates:
                candidates = [
                    index for index in range(len(self._registers))
                    if index not in {self._one_index, source_a, source_b}
                ]
            if not candidates:
                candidates = [index for index in range(len(self._registers)) if index != self._one_index]
            destination = min(candidates, key=self._eviction_priority)

        self._instructions.append(Instruction(operator, source_a, source_b, destination))
        self._registers[destination] = result
        self._touch(destination)
        return destination

    def _touch(self, index: int) -> None:
        self._last_used[index] = self._clock
        self._clock += 1

    def _eviction_priority(self, index: int) -> tuple[int, int]:
        """Prefer evicting stale values that no upcoming target encoding uses."""
        value = self._registers[index]
        future_uses = (
            self._future_use_counts.get(value, 0)
            if self._preserve_future_values and value is not None
            else 0
        )
        return future_uses, self._last_used[index]


def _signed_binary_digits(value: int) -> list[int]:
    """Return the non-adjacent signed binary representation of a positive integer."""
    digits: list[int] = []
    while value:
        if value % 2 == 0:
            digit = 0
        else:
            digit = 2 - value % 4
            value -= digit
        digits.append(digit)
        value //= 2
    return list(reversed(digits))


def _windowed_signed_binary_digits(value: int, width: int) -> list[int]:
    """Return a width-w non-adjacent signed-binary representation."""
    if value <= 0:
        raise ValueError("Windowed signed-binary encoding requires a positive value")
    if width < 2:
        raise ValueError("Window width must be at least two")
    digits: list[int] = []
    modulus = 1 << width
    midpoint = 1 << (width - 1)
    while value:
        if value & 1:
            digit = value % modulus
            if digit >= midpoint:
                digit -= modulus
            value -= digit
        else:
            digit = 0
        digits.append(digit)
        value //= 2
    return list(reversed(digits))


def _easy_first_target_order(targets: tuple[int, ...], base: int = 32) -> tuple[int, ...]:
    """Order targets by estimated balanced-radix cost, then by numeric value."""
    if base < 4 or base % 2:
        raise ValueError("Balanced-radix ordering requires an even base of at least four")

    def estimated_cost(value: int) -> int:
        digits = []
        while value:
            digit = value % base
            if digit >= base // 2:
                digit -= base
            digits.append(digit)
            value = (value - digit) // base
        if not digits:
            return 0
        return len(digits) - 1 + sum(digit != 0 for digit in digits[:-1])

    return tuple(sorted(targets, key=lambda value: (estimated_cost(value), value)))


class AuthorialSynthesisSolver:
    """Select the shortest complete result from authored synthesis strategies.

    Every pass constructs its program from puzzle inputs alone. The strategies
    compare a positional baseline, a bounded arithmetic search, and a seeded
    small-constant basis that may be reused across multiple targets.
    """

    def __init__(
        self,
        *,
        reverse_depth: int = 2,
        reverse_beam_width: int = 16,
        constant_basis_limit: int = 40,
        shared_factor_limit: int = 2,
        persistent_expression_cost: int = 2,
        expression_factor_search: bool = True,
    ) -> None:
        """Configure the deeper authored pass while preserving fallback searches."""
        if (
            reverse_depth < 1
            or reverse_beam_width < 1
            or constant_basis_limit < 0
            or shared_factor_limit < 0
            or persistent_expression_cost < 1
            or not isinstance(expression_factor_search, bool)
        ):
            raise ValueError("Search parameters must be positive and basis limit nonnegative")
        self._reverse_depth = reverse_depth
        self._reverse_beam_width = reverse_beam_width
        self._constant_basis_limit = constant_basis_limit
        self._shared_factor_limit = shared_factor_limit
        self._persistent_expression_cost = persistent_expression_cost
        self._expression_factor_search = expression_factor_search

    def solve(self, puzzle: Puzzle) -> list[Instruction]:
        """Return the shortest valid program generated by the available strategies."""
        baseline = BinaryConstructionSolver().solve(puzzle, use_shallow=False)
        target_order = _easy_first_target_order(puzzle.targets)
        available_seed_limit = min(
            puzzle.value_limit,
            max(0, puzzle.registers - len(puzzle.starting_values) - 2),
        )
        seed_limits = sorted(
            {
                min(limit, self._constant_basis_limit, available_seed_limit)
                for limit in (8, 16)
            }
        )
        if self._constant_basis_limit not in (8, 16):
            seed_limits.append(min(
                self._constant_basis_limit,
                available_seed_limit,
            ))
        candidates = [baseline]
        for seed_limit in seed_limits:
            seeded = BinaryConstructionSolver(
                reverse_depth=self._reverse_depth,
                reverse_beam_width=self._reverse_beam_width,
                preserve_future_values=True,
            ).solve(
                puzzle,
                target_order=target_order,
                use_shallow=True,
                seed_limit=seed_limit,
            )
            candidates.append(seeded)
        if self._shared_factor_limit and seed_limits:
            shared = BinaryConstructionSolver(
                reverse_depth=self._reverse_depth,
                reverse_beam_width=self._reverse_beam_width,
                preserve_future_values=True,
            ).solve(
                puzzle,
                target_order=target_order,
                use_shallow=True,
                seed_limit=max(seed_limits),
                shared_factor_limit=self._shared_factor_limit,
            )
            candidates.append(shared)
            for seed_limit in seed_limits:
                dynamic = BinaryConstructionSolver(
                    reverse_depth=self._reverse_depth,
                    reverse_beam_width=self._reverse_beam_width,
                    persistent_expression_cost=(
                        self._persistent_expression_cost if seed_limit == 8 else 1
                    ),
                    expression_factor_search=(
                        self._expression_factor_search if seed_limit == 8 else False
                    ),
                    preserve_future_values=True,
                ).solve(
                    puzzle,
                    target_order=target_order,
                    use_shallow=True,
                    seed_limit=seed_limit,
                    shared_factor_limit=self._shared_factor_limit,
                    dynamic_order=True,
                )
                candidates.append(dynamic)
        best_candidate = min(candidates, key=len)
        candidate = DeadCodeEliminator.optimize(
            puzzle,
            best_candidate,
            strategy="greedy-cone",
        )
        return ValueDagCompactor.optimize(puzzle, candidate)

