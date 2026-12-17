"""Bounded local synthesis for replay-preserving instruction windows."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterable

from .models import Instruction, Puzzle
from .simulator import ProgramError, simulate


RegisterState = tuple[int | None, ...]
SearchState = tuple[RegisterState, int]


@dataclass(frozen=True, slots=True)
class WindowRepairResult:
    """Search outcome for one half-open instruction window."""

    replacement: tuple[Instruction, ...] | None
    states_visited: int
    status: str


@dataclass(frozen=True, slots=True)
class WindowTrace:
    """Program boundary states and written values reused across window queries."""

    instructions: tuple[Instruction, ...]
    register_states: tuple[RegisterState, ...]
    produced_values: tuple[int, ...]
    target_bits: tuple[tuple[int, int], ...]
    target_masks_before: tuple[int, ...]
    target_masks_after: tuple[int, ...]


def trace_program(puzzle: Puzzle, program: Iterable[Instruction]) -> WindowTrace:
    """Validate and trace a complete program once for multiple window queries."""
    instructions = tuple(program)
    simulate(puzzle, instructions)
    registers: list[int | None] = [None] * puzzle.registers
    registers[: len(puzzle.starting_values)] = puzzle.starting_values
    boundaries = [tuple(registers)]
    produced: list[int] = []
    for instruction in instructions:
        left = registers[instruction.source_a]
        right = registers[instruction.source_b]
        if left is None or right is None:
            raise AssertionError("Validated program unexpectedly reads an empty register")
        result = _apply(instruction, left, right)
        registers[instruction.destination] = result
        produced.append(result)
        boundaries.append(tuple(registers))
    target_bits = {
        target: 1 << index for index, target in enumerate(puzzle.targets)
    }
    before = [0] * (len(instructions) + 1)
    for index, result in enumerate(produced):
        before[index + 1] = before[index] | target_bits.get(result, 0)
    for value in puzzle.starting_values:
        before[0] |= target_bits.get(value, 0)
    # The prefix masks above must include starting values at every boundary.
    initial_mask = before[0]
    for index in range(1, len(before)):
        before[index] |= initial_mask
    after = [0] * (len(instructions) + 1)
    for index in range(len(instructions) - 1, -1, -1):
        after[index] = after[index + 1] | target_bits.get(produced[index], 0)

    return WindowTrace(
        instructions,
        tuple(boundaries),
        tuple(produced),
        tuple(target_bits.items()),
        tuple(before),
        tuple(after),
    )


def repair_window(
    puzzle: Puzzle,
    program: Iterable[Instruction],
    start: int,
    stop: int,
    *,
    max_states: int = 2_000,
    trace: WindowTrace | None = None,
) -> WindowRepairResult:
    """Find a shorter block that preserves live-out values and required target hits.

    The replacement search is exact within its explicit state bound. It writes
    only to registers written by the original block or a small pool of initially
    empty registers. A result is returned only if the unchanged suffix observes
    exactly the same values and all targets whose sole original hit was inside
    the removed block are still reached.
    """
    instructions = tuple(program)
    if isinstance(start, bool) or not isinstance(start, int) or start < 0:
        raise ValueError("start must be a nonnegative integer")
    if isinstance(stop, bool) or not isinstance(stop, int) or not start < stop <= len(instructions):
        raise ValueError("stop must be greater than start and within the program")
    if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states < 1:
        raise ValueError("max_states must be a positive integer")

    original_length = stop - start
    window_trace = trace if trace is not None else trace_program(puzzle, instructions)
    if window_trace.instructions != instructions:
        raise ValueError("trace must describe the supplied program")
    registers_at_boundaries = window_trace.register_states
    produced_values = window_trace.produced_values
    initial_registers = registers_at_boundaries[start]
    original_outputs = registers_at_boundaries[stop]
    all_target_mask = (1 << len(puzzle.targets)) - 1
    relevant_suffix_mask = all_target_mask & ~window_trace.target_masks_before[start]
    live_out = _live_out_registers(
        instructions,
        stop,
        produced_values,
        dict(window_trace.target_bits),
        relevant_suffix_mask,
    )
    required_mask = (
        window_trace.target_masks_before[stop]
        & ~window_trace.target_masks_before[start]
        & ~window_trace.target_masks_after[stop]
    )
    all_target_bits = dict(window_trace.target_bits)
    required_targets = tuple(
        target for target, bit in window_trace.target_bits if required_mask & bit
    )
    target_bits = {
        target: 1 << index for index, target in enumerate(required_targets)
    }
    goal_mask = (1 << len(required_targets)) - 1
    if _matches_goal(initial_registers, original_outputs, live_out, 0, goal_mask):
        shortened = instructions[:start] + instructions[stop:]
        try:
            simulate(puzzle, shortened)
        except ProgramError:
            pass
        else:
            return WindowRepairResult((), 1, "optimal")

    writable = {instruction.destination for instruction in instructions[start:stop]}
    empty_registers = [
        register for register, value in enumerate(initial_registers) if value is None
    ][:original_length]
    writable.update(empty_registers)
    if not writable:
        return WindowRepairResult(None, 1, "infeasible")

    if original_length == 2:
        return _repair_two_instruction_window(
            puzzle,
            instructions,
            start,
            stop,
            initial_registers,
            original_outputs,
            live_out,
            required_targets,
            target_bits,
            writable,
        )

    initial: SearchState = (initial_registers, 0)
    queue = deque([(initial, 0)])
    parents: dict[SearchState, tuple[SearchState, Instruction] | None] = {initial: None}

    while queue:
        state, depth = queue.popleft()
        registers, covered_mask = state
        if depth >= original_length - 1:
            continue
        defined = [(index, value) for index, value in enumerate(registers) if value is not None]
        for operator, result, source_a, source_b in _legal_operations(defined, puzzle.value_limit):
            next_mask = covered_mask | target_bits.get(result, 0)
            for destination in sorted(writable):
                if registers[destination] == result:
                    continue
                updated = list(registers)
                updated[destination] = result
                next_state: SearchState = (tuple(updated), next_mask)
                if next_state in parents:
                    continue
                if len(parents) >= max_states:
                    return WindowRepairResult(None, len(parents), "state_limit")
                instruction = Instruction(operator, source_a, source_b, destination)
                parents[next_state] = (state, instruction)
                next_depth = depth + 1
                if _matches_goal(
                    next_state[0], original_outputs, live_out, next_mask, goal_mask
                ):
                    replacement = tuple(_reconstruct(next_state, parents))
                    if len(replacement) >= original_length:
                        raise AssertionError("Window BFS returned a non-improving replacement")
                    candidate = instructions[:start] + replacement + instructions[stop:]
                    try:
                        simulate(puzzle, candidate)
                    except ProgramError:
                        continue
                    return WindowRepairResult(replacement, len(parents), "optimal")
                queue.append((next_state, next_depth))

    return WindowRepairResult(None, len(parents), "infeasible")


def _apply(instruction: Instruction, left: int, right: int) -> int:
    """Apply one already-known legal operation during tracing."""
    if instruction.operator == "+":
        return left + right
    if instruction.operator == "-":
        return left - right
    if instruction.operator == "*":
        return left * right
    return left // right


def _live_out_registers(
    instructions: tuple[Instruction, ...],
    stop: int,
    produced_values: tuple[int, ...],
    target_bits: dict[int, int],
    relevant_target_mask: int,
) -> frozenset[int]:
    """Find suffix inputs needed by later reads or target outputs not hit earlier."""
    live: set[int] = set()
    for index in range(len(instructions) - 1, stop - 1, -1):
        instruction = instructions[index]
        output_is_target = bool(target_bits.get(produced_values[index], 0) & relevant_target_mask)
        if instruction.destination in live or output_is_target:
            live.discard(instruction.destination)
            live.update((instruction.source_a, instruction.source_b))
    return frozenset(live)


def _repair_two_instruction_window(
    puzzle: Puzzle,
    instructions: tuple[Instruction, ...],
    start: int,
    stop: int,
    initial_registers: RegisterState,
    expected_registers: RegisterState,
    live_out: frozenset[int],
    required_targets: tuple[int, ...],
    target_bits: dict[int, int],
    writable: set[int],
) -> WindowRepairResult:
    """Exhaustively check every legal one-instruction replacement."""
    changed_outputs = [
        register
        for register in live_out
        if initial_registers[register] != expected_registers[register]
    ]
    if len(changed_outputs) > 1 or len(required_targets) > 1:
        return WindowRepairResult(None, 1, "infeasible")
    if changed_outputs:
        destination = changed_outputs[0]
        if destination not in writable:
            return WindowRepairResult(None, 1, "infeasible")
        destinations = (destination,)
        required_value = expected_registers[destination]
    else:
        destinations = tuple(sorted(writable.difference(live_out)))
        required_value = required_targets[0] if required_targets else None
    if not destinations:
        return WindowRepairResult(None, 1, "infeasible")

    defined = [(index, value) for index, value in enumerate(initial_registers) if value is not None]
    states_examined = 0
    for operator, result, source_a, source_b in _legal_operations(defined, puzzle.value_limit):
        states_examined += 1
        if required_value is not None and result != required_value:
            continue
        if required_targets and result not in required_targets:
            continue
        for destination in destinations:
            if initial_registers[destination] == result:
                continue
            updated = list(initial_registers)
            updated[destination] = result
            if not _matches_goal(
                tuple(updated),
                expected_registers,
                live_out,
                target_bits.get(result, 0),
                (1 << len(required_targets)) - 1,
            ):
                continue
            replacement = (Instruction(operator, source_a, source_b, destination),)
            candidate = instructions[:start] + replacement + instructions[stop:]
            try:
                simulate(puzzle, candidate)
            except ProgramError:
                continue
            return WindowRepairResult(replacement, states_examined, "optimal")
    return WindowRepairResult(None, states_examined, "infeasible")


def _legal_operations(
    defined: list[tuple[int, int]],
    value_limit: int,
):
    """Yield every distinct legal ordered arithmetic result from live registers."""
    for left_position, (source_a, left) in enumerate(defined):
        for source_b, right in defined[left_position:]:
            results = [
                ("+", left + right, source_a, source_b),
                ("*", left * right, source_a, source_b),
            ]
            if left > right:
                results.append(("-", left - right, source_a, source_b))
            elif right > left:
                results.append(("-", right - left, source_b, source_a))
            if right and left % right == 0:
                results.append(("/", left // right, source_a, source_b))
            if source_a != source_b and left and right % left == 0:
                results.append(("/", right // left, source_b, source_a))
            for operator, result, ordered_a, ordered_b in results:
                if 1 <= result <= value_limit:
                    yield operator, result, ordered_a, ordered_b


def _matches_goal(
    registers: RegisterState,
    expected: RegisterState,
    live_out: frozenset[int],
    covered_mask: int,
    goal_mask: int,
) -> bool:
    """Check suffix equivalence and all target hits required from this window."""
    return covered_mask == goal_mask and all(
        registers[index] == expected[index] for index in live_out
    )


def _reconstruct(
    state: SearchState,
    parents: dict[SearchState, tuple[SearchState, Instruction] | None],
) -> list[Instruction]:
    """Reconstruct the shortest locally synthesized instruction block."""
    program: list[Instruction] = []
    current = state
    while parents[current] is not None:
        parent, instruction = parents[current]
        program.append(instruction)
        current = parent
    program.reverse()
    return program
