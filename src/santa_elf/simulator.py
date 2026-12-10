"""Independent reference simulator for the competition's register machine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .models import Instruction, MAX_INSTRUCTIONS, Puzzle


class ProgramError(ValueError):
    """Raised when an instruction is illegal or fails to cover all targets."""


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Observable result of a successful program replay."""

    final_registers: tuple[int | None, ...]
    covered_targets: frozenset[int]
    instruction_count: int


def simulate(puzzle: Puzzle, program: Iterable[Instruction]) -> SimulationResult:
    """Replay a program and enforce arithmetic, register, and coverage rules."""
    instructions = tuple(program)
    if len(instructions) > MAX_INSTRUCTIONS:
        raise ProgramError(f"Program exceeds {MAX_INSTRUCTIONS} instructions")

    registers: list[int | None] = [None] * puzzle.registers
    registers[: len(puzzle.starting_values)] = puzzle.starting_values
    target_set = set(puzzle.targets)
    covered = target_set.intersection(puzzle.starting_values)

    for step, instruction in enumerate(instructions, start=1):
        left = registers[instruction.source_a]
        right = registers[instruction.source_b]
        if left is None or right is None:
            raise ProgramError(f"Step {step} reads an undefined register")
        result = _apply(instruction, left, right, step)
        if result > puzzle.value_limit:
            raise ProgramError(f"Step {step} exceeds value_limit")
        registers[instruction.destination] = result
        if result in target_set:
            covered.add(result)

    missing = target_set.difference(covered)
    if missing:
        preview = ", ".join(map(str, sorted(missing)[:10]))
        raise ProgramError(f"Program does not cover targets: {preview}")
    return SimulationResult(tuple(registers), frozenset(covered), len(instructions))


def _apply(instruction: Instruction, left: int, right: int, step: int) -> int:
    operator = instruction.operator
    if operator == "+":
        return left + right
    if operator == "-":
        if left <= right:
            raise ProgramError(f"Step {step} subtraction must produce a positive value")
        return left - right
    if operator == "*":
        return left * right
    if left % right:
        raise ProgramError(f"Step {step} division must be exact")
    return left // right

