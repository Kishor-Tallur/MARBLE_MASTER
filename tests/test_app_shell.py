"""Headless tests for the initial application shell."""

from __future__ import annotations

import unittest

from config import WINDOW_HEIGHT, WINDOW_WIDTH
from engine.board import english_classic
from engine.state import BoardState, legal_moves
from interface.app import GameApplication
from solver.search import find_solution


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


if __name__ == "__main__":
    unittest.main()
