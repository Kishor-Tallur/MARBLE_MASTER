"""Headless tests for the initial application shell."""

from __future__ import annotations

import unittest
import json
import subprocess
import sys
from pathlib import Path

from config import WINDOW_HEIGHT, WINDOW_WIDTH
from engine.board import (
    diamond_grid,
    english_classic,
    fortress_grid,
    mini_cross,
    triangle_grid,
)
from engine.bitboard import apply_move_mask, movement_masks, occupancy_mask, occupied_positions
from engine.state import BoardState, legal_moves
from generator.level_generator import generate_reverse_puzzle
from interface.app import GameApplication
from solver.search import find_solution, find_solution_to_target
from solver.search import search
from solver.solution_validator import validate_solution
from tools.campaign_validator import validate_manifest


class ApplicationShellTests(unittest.TestCase):
    def test_headless_shell_renders_a_frame(self) -> None:
        application = GameApplication(headless=True)
        application.run()

        self.assertEqual(application.canvas.get_size(), (WINDOW_WIDTH, WINDOW_HEIGHT))
        self.assertFalse(application.running)

    def test_english_classic_geometry_has_33_holes(self) -> None:
        geometry = english_classic()
        self.assertEqual(geometry.hole_count, 33)
        self.assertFalse(geometry.is_valid((-1, 0)))
        self.assertTrue(geometry.is_valid((3, 3)))

    def test_dynamic_level_geometries_have_expected_shapes(self) -> None:
        self.assertEqual(mini_cross().hole_count, 17)
        self.assertEqual(diamond_grid().hole_count, 13)
        self.assertEqual(triangle_grid().hole_count, 15)
        self.assertEqual(fortress_grid().hole_count, 29)

    def test_english_classic_center_empty_start_is_solvable(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        solution = find_solution(geometry, state)

        self.assertIsNotNone(solution)
        self.assertEqual(len(solution or ()), 31)

    def test_undo_restores_exact_previous_state_and_move_count(self) -> None:
        application = GameApplication(headless=True)
        moves = legal_moves(application.geometry, application.state)
        self.assertTrue(moves)

        move = moves[0]
        before = application.state
        application._apply_move(move)
        application.undo()

        self.assertEqual(application.state, before)
        self.assertEqual(application.move_count, 0)
        self.assertTrue(application.history == [])

    def test_one_marble_with_no_moves_is_victory(self) -> None:
        application = GameApplication(headless=True)
        application.state = BoardState(frozenset({(3, 3)}))
        application._check_position()
        self.assertEqual(application.result, "victory")

    def test_multiple_marble_dead_end_is_failure(self) -> None:
        application = GameApplication(headless=True)
        application.state = BoardState(frozenset({(0, 2), (6, 4)}))
        application._check_position()
        self.assertEqual(application.result, "failure")

    def test_hint_usage_is_limited_to_ten(self) -> None:
        application = GameApplication(headless=True)

        for _ in range(application.hint_max):
            application.show_hint()

        self.assertEqual(application.hints_remaining, 0)

        application.show_hint()
        self.assertEqual(application.hints_remaining, 0)
        self.assertEqual(application.feedback, "No hints remaining")
        self.assertTrue(application.feedback_error)

    def test_restart_restores_ten_hints(self) -> None:
        application = GameApplication(headless=True)
        application.show_hint()
        application.restart()

        self.assertEqual(application.hints_remaining, 10)

    def test_solution_playback_is_locked(self) -> None:
        application = GameApplication(headless=True)
        application.play_solution()

        self.assertFalse(application.solution_playback)
        self.assertEqual(application.playback_moves, [])
        self.assertEqual(application.feedback, "Solution is locked")
        self.assertTrue(application.feedback_error)

    def test_bitboard_round_trip_and_move_application(self) -> None:
        geometry = english_classic()
        positions = frozenset({(3, 1), (3, 2), (3, 3)})
        mask = occupancy_mask(geometry, positions)

        self.assertEqual(occupied_positions(geometry, mask), positions)
        source, jumped, destination = next(
            move for move in movement_masks(geometry)
            if move[0] & mask and move[1] & mask and move[2] & mask == 0
        )
        moved = apply_move_mask(mask, source, jumped, destination, geometry)
        self.assertEqual(moved.bit_count(), 2)

    def test_targeted_solver_reaches_requested_hole(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        solution = find_solution_to_target(geometry, state, (3, 3))

        self.assertIsNotNone(solution)
        final = state
        for move in solution or ():
            final = final.apply_move(geometry, move)
        self.assertEqual(final.occupancy, frozenset({(3, 3)}))

    def test_reverse_generation_is_deterministic_and_replays(self) -> None:
        geometry = english_classic()
        first = generate_reverse_puzzle(
            geometry,
            target=(3, 3),
            marble_count=12,
            seed=1729,
        )
        second = generate_reverse_puzzle(
            geometry,
            target=(3, 3),
            marble_count=12,
            seed=1729,
        )

        self.assertEqual(first, second)
        self.assertEqual(first.start.marble_count(), 12)
        state = first.start
        for move in first.solution:
            state = state.apply_move(geometry, move)
        self.assertEqual(state.occupancy, frozenset({(3, 3)}))

    def test_off_board_and_malformed_moves_are_rejected_without_state_change(self) -> None:
        geometry = english_classic()
        state = BoardState(frozenset({(3, 1), (3, 2), (3, 3)}))
        invalid_moves = (
            ((-1, 0), (0, 0), (1, 0)),
            ((8, 8), (8, 7), (8, 6)),
            ((3, 1), (3, 2), (3, 4)),
            ((3, 1), (4, 2), (5, 3)),
        )

        for move in invalid_moves:
            self.assertFalse(state.can_move(geometry, move))
            with self.assertRaises(ValueError):
                state.apply_move(geometry, move)
        self.assertEqual(state.occupancy, frozenset({(3, 1), (3, 2), (3, 3)}))

    def test_missing_middle_empty_source_and_occupied_destination_are_rejected(self) -> None:
        geometry = english_classic()
        state = BoardState(frozenset({(3, 1), (3, 3)}))

        self.assertFalse(state.can_move(geometry, ((3, 1), (3, 2), (3, 3))))
        self.assertFalse(state.can_move(geometry, ((3, 0), (3, 1), (3, 2))))

        occupied_destination = BoardState(frozenset({(3, 1), (3, 2), (3, 3)}))
        self.assertFalse(occupied_destination.can_move(geometry, ((3, 1), (3, 2), (3, 3))))

    def test_invalid_empty_positions_and_state_integrity_are_rejected(self) -> None:
        geometry = english_classic()

        with self.assertRaises(ValueError):
            BoardState.from_marble_count(geometry, {(-1, 0)})

        corrupt = BoardState(frozenset({(99, 99)}))
        with self.assertRaises(ValueError):
            legal_moves(geometry, corrupt)

    def test_valid_orthogonal_move_applies_exactly_once(self) -> None:
        geometry = english_classic()
        state = BoardState(frozenset({(3, 1), (3, 2), (3, 3)}))
        move = ((3, 1), (3, 2), (3, 3))

        self.assertFalse(state.can_move(geometry, move))

        state = BoardState(frozenset({(3, 1), (3, 2), (3, 4)}))
        move = ((3, 1), (3, 2), (3, 3))
        self.assertTrue(state.can_move(geometry, move))
        moved = state.apply_move(geometry, move)
        self.assertEqual(moved.marble_count(), 2)
        self.assertEqual(moved.occupancy, frozenset({(3, 3), (3, 4)}))

    def test_restart_after_multiple_moves_restores_initial_state(self) -> None:
        application = GameApplication(headless=True)
        initial = application.state
        applied = 0
        while applied < 2:
            moves = legal_moves(application.geometry, application.state)
            if not moves:
                break
            move = moves[0]
            if application.state.can_move(application.geometry, move):
                application._apply_move(move)
                applied += 1

        self.assertGreaterEqual(application.move_count, 1)
        application.restart()
        self.assertEqual(application.state, initial)
        self.assertEqual(application.move_count, 0)
        self.assertEqual(application.history, [])
        self.assertEqual(application.hints_remaining, application.hint_max)

    def test_pause_resume_and_timer_state(self) -> None:
        application = GameApplication(headless=True)

        application._toggle_pause()
        self.assertTrue(application.paused)

        application._toggle_pause()
        self.assertFalse(application.paused)
        self.assertGreaterEqual(application.elapsed, 0)

    def test_browser_progress_normalizer_is_outside_safe_read(self) -> None:
        source = (Path(__file__).resolve().parents[1] / "web" / "game.js").read_text(
            encoding="utf-8"
        )
        safe_read = source.index("function safeRead(key, fallback)")
        normalize = source.index("function normalizeProgress", safe_read)
        self.assertIn("  }\n\n  function normalizeProgress", source[safe_read:normalize + 40])

        self.assertGreater(normalize, safe_read)

    def test_independent_validator_accepts_solver_solution(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        solution = find_solution_to_target(geometry, state, (3, 3))

        result = validate_solution(geometry, state, solution or (), target=(3, 3))

        self.assertTrue(result.valid)
        self.assertEqual(result.initial_marble_count, 32)
        self.assertEqual(result.final_marble_count, 1)
        self.assertEqual(result.moves_replayed, len(solution or ()))

    def test_independent_validator_rejects_invalid_and_wrong_final_solution(self) -> None:
        geometry = english_classic()
        state = BoardState(frozenset({(3, 1), (3, 2), (3, 3)}))

        invalid = validate_solution(
            geometry,
            state,
            (((-1, 0), (0, 0), (1, 0)),),
        )
        wrong_final = validate_solution(
            geometry,
            state,
            (((3, 1), (3, 2), (3, 3)),),
            target=(3, 3),
            remaining_count=1,
        )

        self.assertFalse(invalid.valid)
        self.assertTrue(invalid.errors)
        self.assertFalse(wrong_final.valid)

    def test_search_cancellation_and_node_budget_return_incomplete(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})

        cancelled = search(
            geometry,
            state,
            cancelled=lambda: True,
            node_limit=10,
        )
        exhausted = search(
            geometry,
            state,
            node_limit=1,
        )

        self.assertFalse(cancelled.metrics.completed)
        self.assertEqual(cancelled.metrics.limit_reached, "cancelled")
        self.assertIsNone(cancelled.solution)
        self.assertFalse(exhausted.metrics.completed)
        self.assertEqual(exhausted.metrics.limit_reached, "node_limit")

    def test_search_timeout_is_bounded_and_reported(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})

        result = search(geometry, state, timeout_seconds=0.000001, node_limit=10)

        self.assertFalse(result.metrics.completed)
        self.assertEqual(result.metrics.limit_reached, "timeout")
        self.assertIsNone(result.solution)

    def test_impossible_position_completes_without_solution(self) -> None:
        geometry = english_classic()
        state = BoardState(frozenset({(0, 2), (6, 4)}))

        result = search(geometry, state)

        self.assertTrue(result.metrics.completed)
        self.assertFalse(result.metrics.solution_found)
        self.assertIsNone(result.solution)

    def test_target_aware_solution_is_independently_validated(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        result = search(geometry, state, target=(3, 3))

        self.assertTrue(result.metrics.completed)
        self.assertIsNotNone(result.solution)
        validation = validate_solution(
            geometry,
            state,
            result.solution or (),
            target=(3, 3),
        )
        self.assertTrue(validation.valid)

    def test_validator_handles_malformed_solution_input(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})

        for proposed in (None, "not a solution", 123):
            result = validate_solution(geometry, state, proposed)
            self.assertFalse(result.valid)
            self.assertTrue(result.errors)

    def test_reference_movement_fixtures(self) -> None:
        fixture_path = Path(__file__).resolve().parent / "fixtures" / "movement_rules.json"
        fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
        geometry = english_classic()

        for fixture in fixtures:
            valid = {tuple(point) for point in fixture["valid"]}
            occupied = {tuple(point) for point in fixture.get("occupied", fixture["valid"])}
            factories = {
                "english_classic": english_classic,
                "mini_cross": mini_cross,
                "diamond": diamond_grid,
                "triangle": triangle_grid,
                "fortress": fortress_grid,
            }
            geometry_for_fixture = factories.get(
                fixture.get("geometry", "english_classic"),
                english_classic,
            )()
            state = BoardState(frozenset(occupied))
            raw_move = (
                fixture["source"],
                fixture["jumped"],
                fixture["destination"],
            )
            move = tuple(
                tuple(point) if isinstance(point, list) else point
                for point in raw_move
            )
            actual = state.can_move(geometry_for_fixture, move)
            self.assertEqual(actual, fixture["expected"], fixture["name"])

    def test_reference_movement_rules_script_passes(self) -> None:
        root = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [
                "node",
                str(root / "tools" / "reference_movement_rules.js"),
                str(root / "tests" / "fixtures" / "movement_rules.json"),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_campaign_validator_rejects_invalid_manifest_entries(self) -> None:
        manifest = [
            {
                "id": "bad",
                "seed": 1,
                "geometry": "english_classic",
                "starting_positions": [[99, 99]],
                "target": [3, 3],
            },
            {
                "id": "",
                "seed": 2,
                "geometry": "unknown",
                "starting_positions": [],
            },
        ]
        errors = validate_manifest(manifest)

        self.assertTrue(any("off geometry" in error for error in errors))
        self.assertTrue(any("missing ID" in error for error in errors))
        self.assertTrue(any("invalid geometry" in error for error in errors))

    def test_campaign_validator_accepts_center_empty_fixture_structure(self) -> None:
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads(
            (root / "tests" / "fixtures" / "campaign_validator.json").read_text(
                encoding="utf-8"
            )
        )
        errors = validate_manifest(manifest["levels"])

        self.assertTrue(any("invalid target" in error for error in errors))

    def test_memoization_hit_is_reported_on_repeated_state(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})

        result = search(geometry, state)

        self.assertTrue(result.metrics.completed)
        self.assertGreater(result.metrics.memoization_hits, 0)

    def test_python_and_browser_worker_find_center_empty_solution(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        python_result = search(geometry, state)
        self.assertIsNotNone(python_result.solution)

        valid = [row * 7 + col for row, col in sorted(geometry.valid_positions)]
        occupied = [
            row * 7 + col
            for row, col in sorted(state.occupancy)
        ]
        valid_json = json.dumps(valid)
        occupied_json = json.dumps(occupied)
        script = Path(__file__).resolve().parents[1] / "tools" / "solver_worker_parity.js"
        completed = subprocess.run(
            [
                "node",
                str(script),
                valid_json,
                occupied_json,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        worker = json.loads(completed.stdout)
        self.assertIn("solution", worker)
        self.assertIsInstance(worker["solution"], list)
        self.assertEqual(state.marble_count() - len(worker["solution"]), 1)

    def test_python_and_browser_worker_target_aware_center_solution(self) -> None:
        geometry = english_classic()
        state = BoardState.from_marble_count(geometry, {(3, 3)})
        python_result = search(geometry, state, target=(3, 3))
        self.assertTrue(python_result.metrics.completed)
        self.assertIsNotNone(python_result.solution)

        valid = [row * 7 + col for row, col in sorted(geometry.valid_positions)]
        occupied = [row * 7 + col for row, col in sorted(state.occupancy)]
        script = Path(__file__).resolve().parents[1] / "tools" / "solver_worker_parity.js"
        completed = subprocess.run(
            [
                "node",
                str(script),
                json.dumps(valid),
                json.dumps(occupied),
                json.dumps(3 * 7 + 3),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        worker = json.loads(completed.stdout)
        self.assertTrue(worker["completed"])
        self.assertTrue(worker["solutionFound"])
        final = set(occupied)
        for move in worker["solution"]:
            source = move["source"]
            jumped = move["jumped"]
            destination = move["destination"]
            self.assertIn(source, final)
            self.assertIn(jumped, final)
            self.assertNotIn(destination, final)
            final.remove(source)
            final.remove(jumped)
            final.add(destination)
        self.assertEqual(final, {3 * 7 + 3})


if __name__ == "__main__":
    unittest.main()
