"""Input-only structural profiles for puzzle-search routing."""

from __future__ import annotations

from .models import Puzzle


def has_independent_target_profile(puzzle: Puzzle) -> bool:
    """Return whether targets have the narrow range seen in independent practice puzzles.

    The predicate depends only on the puzzle inputs. It is a search heuristic,
    not a claim that the hidden generation family is known for scored puzzles.
    """
    return len(puzzle.targets) >= 7 and max(puzzle.targets) <= 16 * min(puzzle.targets)
