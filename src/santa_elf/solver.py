"""Deterministic correctness-first baseline solver."""

from __future__ import annotations

from .models import Instruction, Puzzle


class BinaryConstructionSolver:
    """Construct targets from one using binary doubling and conditional addition.

    The method provides a simple, deterministic upper bound on program length.
    It is not intended to be an optimal addition-chain solver.
    """

    def solve(self, puzzle: Puzzle) -> list[Instruction]:
        """Return a legal program that covers every target in ``puzzle``."""
        starting = list(puzzle.starting_values)
        one_index = next((index for index, value in enumerate(starting) if value == 1), None)

        if one_index is None:
            one_index = puzzle.registers - 1
            seed_index = 0
            instructions = [Instruction("/", seed_index, seed_index, one_index)]
        else:
            instructions = []

        accumulator = next(index for index in range(puzzle.registers) if index != one_index)
        held_values = set(starting)
        held_values.add(1)

        for target in puzzle.targets:
            if target in held_values:
                continue
            instructions.append(Instruction("/", one_index, one_index, accumulator))
            bits = bin(target)[3:]
            for bit in bits:
                instructions.append(Instruction("+", accumulator, accumulator, accumulator))
                if bit == "1":
                    instructions.append(Instruction("+", accumulator, one_index, accumulator))
            held_values.add(target)

        return instructions

