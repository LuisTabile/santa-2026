"""Behavioral tests for the standalone native synthesis kernel."""

from __future__ import annotations

import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from santa_elf.models import Instruction, Puzzle
from santa_elf.simulator import simulate


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("rustc"), "rustc is required for native solver tests")
class NativeBeamTests(unittest.TestCase):
    """Compile once and replay deterministic and randomized native programs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary_directory = tempfile.TemporaryDirectory(prefix="santa-native-test-")
        cls.executable = Path(cls.temporary_directory.name) / "santa-beam.exe"
        cls.test_executable = Path(cls.temporary_directory.name) / "santa-beam-tests.exe"
        result = subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                str(ROOT / "native" / "santa_beam.rs"),
                "-o",
                str(cls.executable),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(f"Native solver failed to compile:\n{result.stderr}")
        test_build = subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "--test",
                str(ROOT / "native" / "santa_beam.rs"),
                "-o",
                str(cls.test_executable),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if test_build.returncode:
            raise RuntimeError(f"Native solver tests failed to compile:\n{test_build.stderr}")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary_directory.cleanup()

    def test_small_arithmetic_fixtures_replay_exactly(self) -> None:
        puzzles = [
            Puzzle("addition", (3,), (1, 2, 5, 8), 100),
            Puzzle("subtraction", (7, 3), (4, 10, 21), 100),
            Puzzle("division", (3, 6), (1, 2, 9, 18), 100),
            Puzzle("duplicates", (2, 2, 5), (4, 7, 10, 25), 100),
            Puzzle("shared_targets", (3,), (6, 12, 24, 48), 100),
            Puzzle("bounded", (7, 11), (18, 77, 121), 121),
        ]
        programs = self.solve(puzzles)
        self.assertEqual(set(programs), {puzzle.puzzle_id for puzzle in puzzles})
        for puzzle in puzzles:
            result = simulate(puzzle, programs[puzzle.puzzle_id])
            self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_register_pressure_is_detected_without_panicking(self) -> None:
        result = subprocess.run(
            [str(self.test_executable)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

    def test_seeded_random_puzzles_replay_and_output_is_deterministic(self) -> None:
        rng = random.Random(20261213)
        puzzles = [self.random_puzzle(rng, index) for index in range(8)]
        first = self.solve(puzzles)
        second = self.solve(puzzles)
        self.assertEqual(first, second)
        for puzzle in puzzles:
            simulate(puzzle, first[puzzle.puzzle_id])

    def test_partial_puzzle_beam_preserves_exact_target_coverage(self) -> None:
        rng = random.Random(4891)
        puzzles = [self.random_puzzle(rng, index) for index in range(4)]
        programs = self.solve(puzzles, puzzle_beam=3)
        for puzzle in puzzles:
            result = simulate(puzzle, programs[puzzle.puzzle_id])
            self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_native_checkpoints_cover_the_unfinished_target_suffix(self) -> None:
        puzzle = Puzzle("checkpoint", (2, 3), (5, 7, 11, 13, 17, 19), 100)
        program = self.solve([puzzle], checkpoint_interval=1)[puzzle.puzzle_id]

        result = simulate(puzzle, program)

        self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_parent_diverse_beam_preserves_exact_target_coverage(self) -> None:
        puzzles = [
            Puzzle("diverse_addition", (3,), (1, 2, 5, 8), 100),
            Puzzle("diverse_shared", (3,), (6, 12, 24, 48), 100),
        ]
        programs = self.solve(
            puzzles,
            puzzle_beam=4,
            parent_diverse=True,
        )
        for puzzle in puzzles:
            result = simulate(puzzle, programs[puzzle.puzzle_id])
            self.assertEqual(result.covered_targets, frozenset(puzzle.targets))

    def test_radix_fallback_shortens_a_large_target_recipe(self) -> None:
        puzzle = Puzzle(
            "large_radix_fallback",
            (694, 1016, 1482),
            (136089845140298986,),
            967142449899302072,
        )

        binary = self.solve([puzzle])[puzzle.puzzle_id]
        radix = self.solve([puzzle], radix_fallbacks=True)[puzzle.puzzle_id]

        self.assertLess(len(radix), len(binary))
        self.assertEqual(simulate(puzzle, radix).covered_targets, frozenset(puzzle.targets))

    def random_puzzle(self, rng: random.Random, index: int) -> Puzzle:
        """Create targets from legal arithmetic over a deterministic seed set."""
        starts = tuple(rng.randint(2, 16) for _ in range(rng.randint(1, 4)))
        available = set(starts)
        values = list(starts)
        for _ in range(20):
            left = rng.choice(values)
            right = rng.choice(values)
            candidates = [left + right, left * right]
            if left > right:
                candidates.append(left - right)
            if left % right == 0:
                candidates.append(left // right)
            candidate = rng.choice(candidates)
            if 0 < candidate <= 10_000 and candidate not in available:
                available.add(candidate)
                values.append(candidate)
        targets = tuple(sorted(rng.sample(sorted(available), min(5, len(available)))))
        return Puzzle(f"random_{index:02d}", starts, targets, 10_000)

    def solve(
        self,
        puzzles: list[Puzzle],
        *,
        puzzle_beam: int = 1,
        parent_diverse: bool = False,
        radix_fallbacks: bool = False,
        checkpoint_interval: int = 0,
    ) -> dict[str, list[Instruction]]:
        """Run the solver with conservative limits and parse every response."""
        lines = []
        for puzzle in puzzles:
            fields = [
                puzzle.puzzle_id,
                str(puzzle.value_limit),
                str(puzzle.registers),
                str(len(puzzle.starting_values)),
                str(len(puzzle.targets)),
                *(str(value) for value in puzzle.starting_values),
                *(str(value) for value in puzzle.targets),
            ]
            lines.append(" ".join(fields))
        command = [
            str(self.executable),
            "--width", "12",
            "--depth", "5",
            "--seeds", "24",
            "--anchors", "32",
            "--expansions", "20000",
            "--puzzle-beam", str(puzzle_beam),
        ]
        if parent_diverse:
            command.extend(["--parent-diverse-beam", "1"])
        if radix_fallbacks:
            command.extend(["--radix-fallbacks", "1"])
        if checkpoint_interval:
            command.extend(["--checkpoint-interval", str(checkpoint_interval)])
        result = subprocess.run(
            command,
            input="\n".join(lines) + "\n",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        programs = {}
        for line in result.stdout.splitlines():
            puzzle_id, raw_count, encoded = line.split("|", maxsplit=2)
            instructions = []
            if encoded:
                for item in encoded.split(";"):
                    operator, left, right, destination = item.split(":")
                    instructions.append(
                        Instruction(operator, int(left), int(right), int(destination))
                    )
            self.assertEqual(len(instructions), int(raw_count))
            current = programs.get(puzzle_id)
            if current is None or len(instructions) < len(current):
                programs[puzzle_id] = instructions
        return programs


if __name__ == "__main__":
    unittest.main()
