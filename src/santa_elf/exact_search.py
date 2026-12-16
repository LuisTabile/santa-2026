"""Bounded exact shortest-program search for tiny Santa 2026 puzzles."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Literal

from .models import Instruction, Puzzle
from .simulator import ProgramError, simulate


SearchStatus = Literal["optimal", "state_limit", "step_limit", "infeasible"]
SearchState = tuple[tuple[int | None, ...], int]


@dataclass(frozen=True, slots=True)
class ExactSearchResult:
    """Outcome of a bounded breadth-first exact search."""

    status: SearchStatus
    program: tuple[Instruction, ...] | None
    states_visited: int
    lower_bound: int


def exact_shortest_program(
    puzzle: Puzzle,
    *,
    max_steps: int = 8,
    max_states: int = 100_000,
) -> ExactSearchResult:
    """Find a shortest legal program by exhaustive register-state BFS.

    The state stores every register value, including empty registers, and a bit
    mask of targets reached at any previous step. Destinations may overwrite
    any live register or write to the first empty register. BFS makes any
    returned program instruction-minimal. Search bounds are explicit; a limit
    result never claims optimality.
    """
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 0:
        raise ValueError("max_steps must be a nonnegative integer")
    if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states < 1:
        raise ValueError("max_states must be a positive integer")

    target_bits = {target: 1 << index for index, target in enumerate(puzzle.targets)}
    goal_mask = (1 << len(puzzle.targets)) - 1
    initial_registers = tuple(puzzle.starting_values) + (None,) * (
        puzzle.registers - len(puzzle.starting_values)
    )
    initial_mask = 0
    for value in puzzle.starting_values:
        initial_mask |= target_bits.get(value, 0)
    initial: SearchState = (initial_registers, initial_mask)
    if initial_mask == goal_mask:
        return ExactSearchResult("optimal", (), 1, 0)

    queue = deque([(initial, 0)])
    parents: dict[SearchState, tuple[SearchState, Instruction] | None] = {initial: None}
    reached_step_limit = False

    while queue:
        state, depth = queue.popleft()
        if depth >= max_steps:
            reached_step_limit = True
            continue
        registers, covered = state
        live_registers = [(index, value) for index, value in enumerate(registers) if value is not None]
        first_empty = next((index for index, value in enumerate(registers) if value is None), None)

        for left_position, (source_a, left_value) in enumerate(live_registers):
            for source_b, right_value in live_registers[left_position:]:
                operations = [
                    ("+", left_value + right_value, source_a, source_b),
                    ("-", left_value - right_value, source_a, source_b),
                    ("*", left_value * right_value, source_a, source_b),
                ]
                if source_a != source_b:
                    operations.append(("-", right_value - left_value, source_b, source_a))
                if right_value and left_value % right_value == 0:
                    operations.append(("/", left_value // right_value, source_a, source_b))
                if source_a != source_b and left_value and right_value % left_value == 0:
                    operations.append(("/", right_value // left_value, source_b, source_a))

                destinations = [index for index, _ in live_registers]
                if first_empty is not None:
                    destinations.append(first_empty)
                for operator, result, operation_source_a, operation_source_b in operations:
                    if not 1 <= result <= puzzle.value_limit:
                        continue
                    for destination in destinations:
                        if registers[destination] == result:
                            continue
                        next_registers = list(registers)
                        next_registers[destination] = result
                        next_mask = covered | target_bits.get(result, 0)
                        next_state: SearchState = (tuple(next_registers), next_mask)
                        if next_state in parents:
                            continue
                        if len(parents) >= max_states:
                            return ExactSearchResult("state_limit", None, len(parents), depth + 1)
                        instruction = Instruction(
                            operator,
                            operation_source_a,
                            operation_source_b,
                            destination,
                        )
                        parents[next_state] = (state, instruction)
                        if next_mask == goal_mask:
                            program = _reconstruct(next_state, parents)
                            try:
                                simulate(puzzle, program)
                            except ProgramError as error:
                                raise AssertionError("Exact search emitted an illegal program") from error
                            return ExactSearchResult("optimal", tuple(program), len(parents), depth + 1)
                        queue.append((next_state, depth + 1))

    status: SearchStatus = "step_limit" if reached_step_limit else "infeasible"
    return ExactSearchResult(status, None, len(parents), max_steps)


def _reconstruct(
    state: SearchState,
    parents: dict[SearchState, tuple[SearchState, Instruction] | None],
) -> list[Instruction]:
    """Follow predecessor links to reconstruct the shortest instruction path."""
    program: list[Instruction] = []
    current = state
    while parents[current] is not None:
        parent, instruction = parents[current]
        program.append(instruction)
        current = parent
    program.reverse()
    return program
