"""Semantics-preserving optimizations for generated register programs."""

from __future__ import annotations

from collections.abc import Iterable

from .models import Instruction, Puzzle
from .simulator import simulate


class DeadCodeEliminator:
    """Remove instructions that do not contribute to required target coverage."""

    @staticmethod
    def optimize(puzzle: Puzzle, program: Iterable[Instruction]) -> list[Instruction]:
        """Return a shorter equivalent program by tracing target dependencies.

        The first instruction that produces each target not present initially is
        retained, along with the transitive producers of its source values.
        Other instructions can be removed because target coverage persists after
        a register is overwritten.
        """
        instructions = tuple(program)
        original_result = simulate(puzzle, instructions)
        registers = list(puzzle.starting_values) + [None] * (
            puzzle.registers - len(puzzle.starting_values)
        )
        producers: list[int | None] = [None] * puzzle.registers
        dependencies: list[set[int]] = []
        target_producers: dict[int, int] = {}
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
                target_producers.setdefault(value, index)

        if target_producers.keys() != uncovered_targets:
            raise AssertionError("Validated program did not record every uncovered target")

        retained = set(target_producers.values())
        pending = list(retained)
        while pending:
            index = pending.pop()
            for dependency in dependencies[index]:
                if dependency not in retained:
                    retained.add(dependency)
                    pending.append(dependency)

        optimized = [
            instruction
            for index, instruction in enumerate(instructions)
            if index in retained
        ]
        optimized_result = simulate(puzzle, optimized)
        if optimized_result.covered_targets != original_result.covered_targets:
            raise AssertionError("Dead-code elimination changed target coverage")
        return optimized
