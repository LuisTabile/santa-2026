"""Deterministic solver with reusable register values and factored constructions."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Instruction, Puzzle


@dataclass(frozen=True, slots=True)
class _Construction:
    """A binary-built value followed by an optional multiply and offset operation."""

    estimated_cost: int
    operand: int
    factor: int | None = None
    offset: int | None = None
    offset_operator: str | None = None


class BinaryConstructionSolver:
    """Build targets with cached binary prefixes and short factored expressions.

    For each target, the solver compares a direct binary construction with forms
    such as ``known * binary_operand``, ``known * binary_operand + known``, and
    ``known * binary_operand - known``. Computed values are retained in registers
    and reused while space remains. This is a deterministic heuristic, not an
    optimal addition-chain solver.
    """

    def solve(self, puzzle: Puzzle) -> list[Instruction]:
        """Return a legal program that covers all targets in ``puzzle``."""
        self._registers: list[int | None] = list(puzzle.starting_values) + [
            None
        ] * (puzzle.registers - len(puzzle.starting_values))
        self._last_used = [0] * puzzle.registers
        self._clock = 1
        self._instructions: list[Instruction] = []
        self._reserved_values: set[int] = set()
        self._value_limit = puzzle.value_limit

        one_index = next(
            (index for index, value in enumerate(self._registers) if value == 1), None
        )
        self._one_index = one_index
        if one_index is not None:
            self._touch(one_index)

        for target in puzzle.targets:
            if self._find(target) is not None:
                continue
            construction = self._choose_construction(target)
            self._reserved_values = {
                value
                for value in (construction.operand, construction.factor, construction.offset)
                if value is not None
            }
            operand_index = self._ensure_binary(construction.operand)
            if construction.factor is not None:
                factor_index = self._find(construction.factor)
                if factor_index is None:
                    raise AssertionError("A selected factor was evicted")
                product = construction.operand * construction.factor
                operand_index = self._write("*", operand_index, factor_index, product)
            if construction.offset is not None:
                offset_index = self._find(construction.offset)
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

        return self._instructions

    def _choose_construction(self, target: int) -> _Construction:
        known_values = sorted({value for value in self._registers if value is not None})
        direct_cost = self._binary_missing_count(target)
        best = _Construction(direct_cost, target)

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
                best = self._prefer(
                    best,
                    _Construction(
                        self._binary_missing_count(quotient) + 1,
                        quotient,
                        factor=factor,
                    ),
                )

            for offset in known_values:
                if offset == 0:
                    continue
                plus_numerator = target - offset
                if plus_numerator > 0 and plus_numerator % factor == 0:
                    quotient = plus_numerator // factor
                    best = self._prefer(
                        best,
                        _Construction(
                            self._binary_missing_count(quotient) + 2,
                            quotient,
                            factor=factor,
                            offset=offset,
                            offset_operator="+",
                        ),
                    )
                minus_numerator = target + offset
                if minus_numerator % factor == 0:
                    quotient = minus_numerator // factor
                    if quotient > 0 and target + offset <= self._value_limit:
                        best = self._prefer(
                            best,
                            _Construction(
                                self._binary_missing_count(quotient) + 2,
                                quotient,
                                factor=factor,
                                offset=offset,
                                offset_operator="-",
                            ),
                        )
        return best

    @staticmethod
    def _prefer(current: _Construction, candidate: _Construction) -> _Construction:
        if candidate.estimated_cost < current.estimated_cost:
            return candidate
        return current

    def _binary_missing_count(self, value: int) -> int:
        """Estimate the number of binary-prefix results not currently held."""
        if value <= 0:
            return 10**9
        known = {register_value for register_value in self._registers if register_value is not None}
        if value in known:
            return 0
        accumulator = 1
        missing = 0 if 1 in known else 1
        for bit in bin(value)[3:]:
            accumulator *= 2
            if accumulator not in known:
                missing += 1
            if bit == "1":
                accumulator += 1
                if accumulator not in known:
                    missing += 1
        return missing

    def _ensure_binary(self, value: int) -> int:
        """Construct ``value`` from one while reusing cached binary prefixes."""
        existing_index = self._find(value)
        if existing_index is not None:
            return existing_index
        if self._one_index is None:
            seed_index = next(
                index for index, register_value in enumerate(self._registers)
                if register_value is not None
            )
            self._one_index = self._write("/", seed_index, seed_index, 1)
        accumulator_index = self._one_index
        accumulator = 1
        for bit in bin(value)[3:]:
            doubled = accumulator * 2
            doubled_index = self._find(doubled)
            if doubled_index is None:
                doubled_index = self._write(
                    "+", accumulator_index, accumulator_index, doubled
                )
            accumulator_index = doubled_index
            accumulator = doubled
            self._touch(accumulator_index)

            if bit == "1":
                incremented = accumulator + 1
                incremented_index = self._find(incremented)
                if incremented_index is None:
                    incremented_index = self._write(
                        "+", accumulator_index, self._one_index, incremented
                    )
                accumulator_index = incremented_index
                accumulator = incremented
                self._touch(accumulator_index)
        return accumulator_index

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
            if value in self._reserved_values
        )
        destination = next(
            (index for index, value in enumerate(self._registers) if value is None), None
        )
        if destination is None:
            candidates = [index for index in range(len(self._registers)) if index not in protected]
            if not candidates:
                candidates = [index for index in range(len(self._registers)) if index not in {self._one_index}]
            destination = min(candidates, key=lambda index: self._last_used[index])

        self._instructions.append(Instruction(operator, source_a, source_b, destination))
        self._registers[destination] = result
        self._touch(destination)
        return destination

    def _touch(self, index: int) -> None:
        self._last_used[index] = self._clock
        self._clock += 1

