"""Semantics-preserving optimizations for generated register programs."""

from __future__ import annotations

from collections.abc import Iterable

from .models import Instruction, Puzzle
from .simulator import ProgramError, simulate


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
