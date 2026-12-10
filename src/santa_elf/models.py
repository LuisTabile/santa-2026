"""Validated domain models for competition puzzles and instructions."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any


REGISTER_COUNT = 48
MAX_INSTRUCTIONS = 4096
MAX_PROGRAM_BYTES = 131072
OPERATORS = frozenset({"+", "-", "*", "/"})


class PuzzleError(ValueError):
    """Raised when puzzle data does not match the competition schema."""


@dataclass(frozen=True, slots=True)
class Instruction:
    """One register operation in `[operator, source_a, source_b, destination]` form."""

    operator: str
    source_a: int
    source_b: int
    destination: int

    def __post_init__(self) -> None:
        if not isinstance(self.operator, str) or self.operator not in OPERATORS:
            raise PuzzleError(f"Unsupported operator: {self.operator!r}")
        for name, value in (
            ("source_a", self.source_a),
            ("source_b", self.source_b),
            ("destination", self.destination),
        ):
            if isinstance(value, bool) or not isinstance(value, int):
                raise PuzzleError(f"{name} must be an integer")
            if not 0 <= value < REGISTER_COUNT:
                raise PuzzleError(f"{name} must be between 0 and 47")

    @classmethod
    def from_json_value(cls, value: Any) -> "Instruction":
        """Parse and validate a four-element instruction array."""
        if not isinstance(value, list) or len(value) != 4:
            raise PuzzleError("Each instruction must be a four-element JSON array")
        return cls(*value)

    def as_list(self) -> list[str | int]:
        """Return the canonical JSON-compatible representation."""
        return [self.operator, self.source_a, self.source_b, self.destination]


@dataclass(frozen=True, slots=True)
class Puzzle:
    """A single scored or practice arithmetic puzzle."""

    puzzle_id: str
    starting_values: tuple[int, ...]
    targets: tuple[int, ...]
    value_limit: int
    registers: int = REGISTER_COUNT

    def __post_init__(self) -> None:
        if not self.puzzle_id:
            raise PuzzleError("Puzzle ID cannot be empty")
        if self.registers != REGISTER_COUNT:
            raise PuzzleError("Competition puzzles must provide exactly 48 registers")
        if not self.starting_values:
            raise PuzzleError("At least one starting value is required")
        if len(self.starting_values) > self.registers:
            raise PuzzleError("Starting values cannot exceed the register count")
        if not _is_positive_integer(self.value_limit):
            raise PuzzleError("value_limit must be a positive integer")
        for label, values in (("starting value", self.starting_values), ("target", self.targets)):
            for value in values:
                if not _is_positive_integer(value):
                    raise PuzzleError(f"Every {label} must be a positive integer")
                if value > self.value_limit:
                    raise PuzzleError(f"Every {label} must not exceed value_limit")
        if not self.targets:
            raise PuzzleError("At least one target is required")
        if tuple(sorted(self.targets)) != self.targets:
            raise PuzzleError("Targets must be in increasing order")

    @classmethod
    def from_csv_row(cls, row: dict[str, str]) -> "Puzzle":
        """Parse the official CSV row representation."""
        required = {"id", "starting_values", "targets", "value_limit", "registers"}
        missing = required.difference(row)
        if missing:
            raise PuzzleError(f"Missing puzzle columns: {', '.join(sorted(missing))}")
        try:
            starting = json.loads(row["starting_values"])
            targets = json.loads(row["targets"])
            if not isinstance(starting, list) or not isinstance(targets, list):
                raise PuzzleError("starting_values and targets must be JSON arrays")
            return cls(
                puzzle_id=row["id"],
                starting_values=tuple(starting),
                targets=tuple(targets),
                value_limit=_parse_integer(row["value_limit"], "value_limit"),
                registers=_parse_integer(row["registers"], "registers"),
            )
        except (json.JSONDecodeError, TypeError) as error:
            raise PuzzleError(f"Invalid puzzle row: {error}") from error


def _parse_integer(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise PuzzleError(f"{name} must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise PuzzleError(f"{name} must be an integer") from error
    if str(parsed) != str(value).strip():
        raise PuzzleError(f"{name} must use an integer representation")
    return parsed


def _is_positive_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0

