"""Tools for solving and validating Santa 2026 calculator puzzles."""

from .models import Instruction, Puzzle, PuzzleError
from .simulator import ProgramError, SimulationResult, simulate
from .solver import BinaryConstructionSolver

__all__ = [
    "BinaryConstructionSolver",
    "Instruction",
    "ProgramError",
    "Puzzle",
    "PuzzleError",
    "SimulationResult",
    "simulate",
]

