"""Independent exhaustive and hint-oriented solver primitives."""

from __future__ import annotations

from functools import lru_cache

from engine.board import BoardGeometry
from engine.state import BoardState, Move, legal_moves


@lru_cache(maxsize=100_000)
def solve_marble_count(
    geometry: BoardGeometry,
    occupancy_tuple: tuple[tuple[int, int], ...],
) -> tuple[Move, ...] | None:
    """Exhaustively find a solution from a state, using memoized DFS."""
    state = BoardState(frozenset(occupancy_tuple))
    moves = legal_moves(geometry, state)
    if state.marble_count() == 1:
        return ()

    for move in moves:
        next_state = state.apply_move(move)
        solution = solve_marble_count(
            geometry,
            tuple(sorted(next_state.occupancy)),
        )
        if solution is not None:
            return (move,) + solution
    return None


def find_solution(geometry: BoardGeometry, state: BoardState) -> tuple[Move, ...] | None:
    return solve_marble_count(geometry, tuple(sorted(state.occupancy)))
