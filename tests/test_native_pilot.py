from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
import subprocess
import threading
import unittest
from unittest.mock import patch

from santa_elf.models import Instruction, Puzzle
from santa_elf.simulator import simulate
from scripts.run_checkpointed_native_pilot import select_checkpointed_sample
from scripts.run_authorial_candidate_graph_pilot import (
    optimize_one,
    order_candidate_programs,
    resolve_alternate_paths,
    select_explicit_sample,
)
from scripts.run_group_rebuild_pilot import (
    rank_intermediate_values,
    rebuild_with_anchors,
    select_anchor_groups,
)
from scripts.run_native_beam_pilot import (
    dependency_greedy_order,
    encode_puzzle,
    parse_native_output,
    run_pilot,
    select_cost_profile_sample,
    select_sample,
)


class NativePilotEncodingTests(unittest.TestCase):
    """Ensure randomized target traversals remain reproducible and complete."""

    def setUp(self) -> None:
        self.puzzle = Puzzle("encoding_fixture", (3, 5), (7, 11, 13, 17, 19), 100)

    def test_seeded_order_is_deterministic(self) -> None:
        first = encode_puzzle(self.puzzle, "random-1701")
        second = encode_puzzle(self.puzzle, "random-1701")

        self.assertEqual(first, second)

    def test_seeded_order_preserves_every_target_once(self) -> None:
        encoded = encode_puzzle(self.puzzle, "random-2909").split()
        start_count = int(encoded[3])
        target_count = int(encoded[4])
        target_start = 5 + start_count
        targets = tuple(map(int, encoded[target_start : target_start + target_count]))

        self.assertEqual(len(targets), len(self.puzzle.targets))
        self.assertEqual(set(targets), set(self.puzzle.targets))

    def test_unknown_target_order_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported target order"):
            encode_puzzle(self.puzzle, "randomized")

    def test_dependency_greedy_unlocks_targets_from_available_values(self) -> None:
        puzzle = Puzzle("dependency", (2, 3), (5, 8, 13), 100)

        order = dependency_greedy_order(puzzle)

        self.assertEqual(order[0], 5)
        self.assertEqual(set(order), set(puzzle.targets))
        self.assertEqual(len(order), len(set(order)))

    def test_dependency_order_is_emitted_by_native_input_encoder(self) -> None:
        puzzle = Puzzle("dependency", (2, 3), (5, 8, 13), 100)

        encoded = encode_puzzle(puzzle, "dependency-greedy").split()
        target_start = 5 + len(puzzle.starting_values)
        target_count = len(puzzle.targets)
        encoded_targets = tuple(map(int, encoded[target_start : target_start + target_count]))

        self.assertEqual(encoded_targets, dependency_greedy_order(puzzle))


class NativeCheckpointOutputTests(unittest.TestCase):
    """Keep the shortest full candidate emitted before native search ends."""

    def test_parser_retains_the_shortest_checkpoint_for_each_puzzle(self) -> None:
        output = "\n".join(
            (
                "checkpoint|3|+:0:0:1;+:1:1:2;+:2:2:3",
                "other|1|+:0:0:1",
                "checkpoint|2|+:0:0:1;+:1:1:2",
                "checkpoint|4|+:0:0:1;+:1:1:2;+:2:2:3;+:3:3:4",
            )
        )

        programs = parse_native_output(output)

        self.assertEqual(len(programs["checkpoint"]), 2)
        self.assertEqual(len(programs["other"]), 1)

    def test_parser_can_discard_only_an_unterminated_timeout_tail(self) -> None:
        complete = "checkpoint|2|+:0:0:1;+:1:1:2\n"
        truncated = complete + "checkpoint|3|+:0:0:1;+:1:1"

        programs = parse_native_output(
            truncated,
            allow_truncated_trailing_line=True,
        )

        self.assertEqual(len(programs["checkpoint"]), 2)
        with self.assertRaises(ValueError):
            parse_native_output(truncated)


class CheckpointedSampleTests(unittest.TestCase):
    """Ensure hard-slice and random sample selection are reproducible."""

    def setUp(self) -> None:
        self.puzzles = tuple(
            Puzzle(f"puzzle_{index}", (2, 3), (5, 7), 100)
            for index in range(8)
        )
        self.baseline = {
            puzzle.puzzle_id: [None] * (100 - index)
            for index, puzzle in enumerate(self.puzzles)
        }

    def test_hard_offset_selects_requested_ranked_slice(self) -> None:
        selected = select_checkpointed_sample(
            self.puzzles,
            self.baseline,
            seed=10,
            hard_count=2,
            hard_offset=3,
            random_count=0,
        )

        self.assertEqual([puzzle.puzzle_id for puzzle in selected], ["puzzle_3", "puzzle_4"])

    def test_random_sample_is_deterministic_and_disjoint(self) -> None:
        kwargs = dict(seed=41, hard_count=2, hard_offset=1, random_count=4)
        first = select_checkpointed_sample(self.puzzles, self.baseline, **kwargs)
        second = select_checkpointed_sample(self.puzzles, self.baseline, **kwargs)
        selected_ids = [puzzle.puzzle_id for puzzle in first]

        self.assertEqual(selected_ids, [puzzle.puzzle_id for puzzle in second])
        self.assertEqual(len(selected_ids), len(set(selected_ids)))


class NativeSampleTests(unittest.TestCase):
    """Ensure native pilots can advance through cost-ranked cases safely."""

    def setUp(self) -> None:
        self.puzzles = tuple(
            Puzzle(f"native_{index}", (2, 3), (5, 7), 100)
            for index in range(8)
        )
        self.baseline = {
            puzzle.puzzle_id: [None] * (100 - index)
            for index, puzzle in enumerate(self.puzzles)
        }

    def test_hard_offset_selects_ranked_slice_and_random_cases_are_disjoint(self) -> None:
        selected = select_sample(
            self.puzzles,
            self.baseline,
            seed=1771,
            hard_count=2,
            hard_offset=3,
            random_count=4,
        )
        selected_ids = [puzzle.puzzle_id for puzzle in selected]

        self.assertEqual(selected_ids[:2], ["native_3", "native_4"])
        self.assertEqual(len(selected_ids), len(set(selected_ids)))


class NativePilotTimeoutTests(unittest.TestCase):
    """Ensure a slow puzzle keeps its valid authorial fallback."""

    def test_timed_out_search_retains_valid_baseline(self) -> None:
        from pathlib import Path
        import subprocess

        from santa_elf.models import Instruction

        puzzle = Puzzle("fixture", (2,), (4,), 100)
        baseline = {
            "fixture": [
                Instruction("+", 0, 0, 1),
                Instruction("+", 0, 0, 1),
            ]
        }
        args = Namespace(
            baseline=Path("baseline.csv"),
            output=Path("candidate.csv"),
            seed=1,
            hard_count=1,
            hard_offset=0,
            random_count=0,
            include_id=[],
            trace=False,
            profile="all",
            width=1,
            depth=1,
            seeds=1,
            anchors=1,
            lift_anchors=0,
            expansions=1,
            candidate_slack=0,
            candidate_limit=1,
            parent_diverse_beam=False,
            radix_fallbacks=False,
            target_orders=("ascending",),
            puzzle_beams=(1,),
            puzzle_timeout=0.01,
            workers=1,
            checkpoint_interval=1,
        )

        with (
            patch("scripts.run_native_beam_pilot.load_puzzles", return_value=(puzzle,)),
            patch("scripts.run_native_beam_pilot.read_submission", return_value=baseline),
            patch("scripts.run_native_beam_pilot.validate_submission", return_value=(1, 1)),
            patch("scripts.run_native_beam_pilot.compile_solver"),
            patch(
                "scripts.run_native_beam_pilot.subprocess.run",
                side_effect=subprocess.TimeoutExpired(
                    "native",
                    0.01,
                    output=b"fixture|1|+:0:0:1\n",
                ),
            ),
            patch("scripts.run_native_beam_pilot.write_submission") as write_submission,
        ):
            run_pilot(args)

        self.assertEqual(
            write_submission.call_args.args[1],
            [("fixture", [Instruction("+", 0, 0, 1)])],
        )


class NativePilotConcurrencyTests(unittest.TestCase):
    """Ensure independent puzzle searches can run concurrently."""

    def test_worker_pool_runs_independent_puzzles_in_parallel(self) -> None:
        puzzles = (
            Puzzle("fixture_a", (2,), (4,), 100),
            Puzzle("fixture_b", (2,), (4,), 100),
        )
        baseline = {
            "fixture_a": [
                Instruction("+", 0, 0, 1),
                Instruction("+", 0, 0, 1),
            ],
            "fixture_b": [Instruction("+", 0, 0, 1)],
        }
        args = Namespace(
            baseline=None,
            output=None,
            seed=1,
            hard_count=1,
            hard_offset=0,
            random_count=0,
            include_id=[puzzle.puzzle_id for puzzle in puzzles],
            trace=False,
            profile="all",
            width=1,
            depth=1,
            seeds=1,
            anchors=1,
            lift_anchors=0,
            expansions=1,
            candidate_slack=0,
            candidate_limit=1,
            parent_diverse_beam=False,
            radix_fallbacks=False,
            target_orders=("ascending", "descending"),
            puzzle_beams=(1,),
            puzzle_timeout=2,
            workers=4,
        )
        barrier = threading.Barrier(4)

        def native_result(command, *, input, **kwargs):
            puzzle_id = input.split()[0]
            barrier.wait(timeout=1)
            return subprocess.CompletedProcess(
                command,
                0,
                f"{puzzle_id}|1|+:0:0:1\n",
                "",
            )

        output = StringIO()
        with (
            patch("scripts.run_native_beam_pilot.load_puzzles", return_value=puzzles),
            patch("scripts.run_native_beam_pilot.read_submission", return_value=baseline),
            patch("scripts.run_native_beam_pilot.validate_submission", return_value=(2, 3)),
            patch("scripts.run_native_beam_pilot.compile_solver"),
            patch("scripts.run_native_beam_pilot.subprocess.run", side_effect=native_result),
            patch("scripts.run_native_beam_pilot.write_submission") as write_submission,
            redirect_stdout(output),
        ):
            run_pilot(args)

        expected = [
            (puzzle.puzzle_id, [Instruction("+", 0, 0, 1)])
            for puzzle in puzzles
        ]
        self.assertEqual(write_submission.call_args.args[1], expected)
        self.assertIn("fixture_a: baseline=2 selected=1 order=ascending/beam1", output.getvalue())
        self.assertIn("fixture_b: baseline=1 selected=1 order=baseline", output.getvalue())


class CostProfileSampleTests(unittest.TestCase):
    """Route bounded searches to reproducible input-only puzzle groups."""

    def test_independent_target_profile_returns_high_cost_matches(self) -> None:
        puzzles = (
            Puzzle("match_low", (2, 3), tuple(range(4, 11)), 100),
            Puzzle("match_high", (2, 3), tuple(range(5, 12)), 100),
            Puzzle("range_outlier", (2, 3), (1, 2, 3, 4, 5, 6, 20), 100),
            Puzzle("too_few", (2, 3), (4, 5, 6), 100),
        )
        baseline = {
            "match_low": [None] * 8,
            "match_high": [None] * 12,
            "range_outlier": [None] * 99,
            "too_few": [None] * 100,
        }

        selected = select_cost_profile_sample(
            puzzles,
            baseline,
            seed=5,
            hard_count=2,
            random_count=0,
            profile="independent-targets",
        )

        self.assertEqual([p.puzzle_id for p in selected], ["match_high", "match_low"])

    def test_many_target_profile_is_deterministic_and_disjoint(self) -> None:
        puzzles = tuple(
            Puzzle(f"many_{i}", (2, 3), tuple(range(4, 4 + target_count)), 100)
            for i, target_count in enumerate((3, 10, 12, 14, 5, 11))
        )
        baseline = {p.puzzle_id: [None] * (i + 1) for i, p in enumerate(puzzles)}
        kwargs = dict(seed=41, hard_count=1, random_count=2, profile="many-targets")

        first = select_cost_profile_sample(puzzles, baseline, **kwargs)
        second = select_cost_profile_sample(puzzles, baseline, **kwargs)
        identifiers = [p.puzzle_id for p in first]

        self.assertEqual(identifiers, [p.puzzle_id for p in second])
        self.assertEqual(len(identifiers), len(set(identifiers)))

    def test_many_target_profile_focuses_on_long_programs(self) -> None:
        puzzles = tuple(
            Puzzle(f"cost_{i}", (2, 3), tuple(range(4, 16)), 100)
            for i in range(4)
        )
        baseline = {puzzle.puzzle_id: [None] * (200 + 100 * i) for i, puzzle in enumerate(puzzles)}

        selected = select_cost_profile_sample(
            puzzles,
            baseline,
            seed=1,
            hard_count=3,
            random_count=0,
            profile="many-targets",
        )

        self.assertEqual([p.puzzle_id for p in selected], ["cost_3", "cost_2", "cost_1"])


class GroupRebuildTests(unittest.TestCase):
    """Check deterministic helper-group extraction and exact rebuild replay."""

    def test_intermediate_ranking_prefers_values_with_more_consumers(self) -> None:
        puzzle = Puzzle("group-rank", (2, 3), (7, 10), 100)
        program = [
            Instruction("+", 0, 1, 2),
            Instruction("+", 2, 0, 3),
            Instruction("+", 2, 1, 4),
            Instruction("+", 2, 2, 5),
        ]

        ranked = rank_intermediate_values(puzzle, program)

        self.assertEqual(ranked[0], 5)
        self.assertNotIn(2, ranked)
        self.assertNotIn(7, ranked)

    def test_anchor_groups_are_seeded_and_disjoint(self) -> None:
        puzzle = Puzzle("group-seed", (2, 3), (7, 10), 100)
        program = [
            Instruction("+", 0, 1, 2),
            Instruction("+", 2, 0, 3),
            Instruction("+", 2, 1, 4),
            Instruction("*", 2, 2, 5),
            Instruction("+", 5, 0, 6),
            Instruction("+", 5, 1, 7),
        ]
        kwargs = dict(seed=17, group_size=2, group_count=2)

        first = select_anchor_groups(puzzle, program, **kwargs)
        second = select_anchor_groups(puzzle, program, **kwargs)

        self.assertEqual(first, second)
        self.assertEqual(len(first), 2)
        self.assertFalse(set(first[0]).intersection(first[1]))

    def test_group_rebuild_covers_original_targets(self) -> None:
        puzzle = Puzzle("group-rebuild", (2, 3), (7, 10), 100)

        candidate = rebuild_with_anchors(puzzle, (5,))

        self.assertEqual(simulate(puzzle, candidate).covered_targets, frozenset(puzzle.targets))


class GraphProducerRestartTests(unittest.TestCase):
    """Ensure graph producer restarts are deterministic and preserve all sources."""

    def test_producer_source_order_restarts_are_seeded(self) -> None:
        programs = [[index] for index in range(10)]

        first = order_candidate_programs(programs, "scored_1", 91, 1)
        second = order_candidate_programs(programs, "scored_1", 91, 1)

        self.assertEqual(first, second)
        self.assertEqual(sorted(first), sorted(programs))
        self.assertNotEqual(first, order_candidate_programs(programs, "scored_1", 91, 2))

    def test_explicit_sample_uses_dataset_order_and_deduplicates_ids(self) -> None:
        puzzles = (
            Puzzle("second", (2,), (3,), 100),
            Puzzle("first", (2,), (4,), 100),
        )

        selected = select_explicit_sample(puzzles, ["first", "second", "first"])

        self.assertEqual([puzzle.puzzle_id for puzzle in selected], ["second", "first"])

    def test_explicit_sample_rejects_unknown_ids(self) -> None:
        puzzles = (Puzzle("known", (2,), (3,), 100),)

        with self.assertRaisesRegex(ValueError, "Unknown scored puzzle IDs"):
            select_explicit_sample(puzzles, ["missing"])

    def test_explicit_alternates_override_the_default_catalog(self) -> None:
        from pathlib import Path

        explicit = [Path("local.csv")]

        self.assertEqual(resolve_alternate_paths(explicit, baseline_only=False), explicit)
        self.assertEqual(resolve_alternate_paths(None, baseline_only=True), [])


class IterativeGraphRewriteTests(unittest.TestCase):
    """Ensure a shorter compiled graph becomes a source in the next round."""

    def test_next_round_reuses_the_previous_candidate(self) -> None:
        puzzle = Puzzle("iterative_rewrite", (1, 2), (3,), 100)
        incumbent = [
            Instruction("+", 0, 1, 2),
            Instruction("+", 0, 0, 3),
        ]
        shorter = [Instruction("+", 0, 1, 2)]

        with patch(
            "scripts.run_authorial_candidate_graph_pilot.ValueDagCompactor.optimize_candidates",
            side_effect=[shorter, shorter],
        ) as optimize:
            result = optimize_one(
                (
                    puzzle,
                    [incumbent],
                    "milp",
                    1.0,
                    False,
                    False,
                    128,
                    8,
                    128,
                    2,
                    0,
                    256,
                    1,
                    2,
                    20261285,
                )
            )

        self.assertEqual(optimize.call_count, 2)
        second_round_sources = optimize.call_args_list[1].args[1]
        self.assertIn(shorter, second_round_sources)
        self.assertEqual(result, ("iterative_rewrite", shorter, 1, 2))


if __name__ == "__main__":
    unittest.main()
