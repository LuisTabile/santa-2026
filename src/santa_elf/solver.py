"""Deterministic solver with reusable register values and factored constructions."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Instruction, Puzzle


@dataclass(frozen=True, slots=True)
class _Construction:
    """An encoded value followed by optional multiplication and offset operations."""

    estimated_cost: int
    operand: int
    factor: int | None = None
    offset: int | None = None
    offset_operator: str | None = None
    encoding: str = "binary"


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
        self._encoding_cost_cache: dict[int, tuple[int, str]] = {}

        one_index = next(
            (index for index, value in enumerate(self._registers) if value == 1), None
        )
        self._one_index = one_index
        if one_index is not None:
            self._touch(one_index)

        for target in puzzle.targets:
            if self._find(target) is not None:
                continue
            self._encoding_cost_cache.clear()
            construction = self._choose_construction(target)
            self._reserved_values = {
                value
                for value in (construction.operand, construction.factor, construction.offset)
                if value is not None
            }
            operand_index = self._ensure_binary(construction.operand, construction.encoding)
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
        return best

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
            for encoding in ("binary", "signed", "wnaf3", "wnaf4")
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
        results: list[int] = []
        if encoding in {"wnaf3", "wnaf4"}:
            width = 3 if encoding == "wnaf3" else 4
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
        elif encoding in {"wnaf3", "wnaf4"}:
            width = 3 if encoding == "wnaf3" else 4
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
        if encoding == "binary":
            digits = [int(bit) for bit in bin(value)[2:]]
        elif encoding == "signed":
            digits = _signed_binary_digits(value)
        elif encoding in {"wnaf3", "wnaf4"}:
            width = 3 if encoding == "wnaf3" else 4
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

