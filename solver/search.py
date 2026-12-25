"""Memoized depth-first marble-solitaire search primitives."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from engine.board import BoardGeometry
from engine.state import BoardState, Move, legal_moves


@dataclass(frozen=True)
class SearchMetrics:
    explored_states: int
    memoization_hits: int
    failed_states: int
    duration_seconds: float
    completed: bool
    solution_found: bool
    optimality_established: bool
    limit_reached: str | None


@dataclass(frozen=True)
class SearchResult:
    solution: tuple[Move, ...] | None
    metrics: SearchMetrics


def search(
    geometry: BoardGeometry,
    initial_state: BoardState,
    *,
    target: tuple[int, int] | None = None,
    timeout_seconds: float = 30.0,
    node_limit: int = 250_000,
    cancelled: Callable[[], bool] | None = None,
) -> SearchResult:
    """Run bounded DFS; optimality and uniqueness are never inferred."""
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    if node_limit <= 0:
        raise ValueError("node_limit must be positive")
    if target is not None and not geometry.is_valid(target):
        raise ValueError(f"Invalid target position: {target}")

    start = time.monotonic()
    memo: dict[tuple[tuple[int, int], ...], tuple[Move, ...] | None] = {}
    explored = 0
    memo_hits = 0
    failed_states = 0
    limit_reached: str | None = None

    def dfs(occupancy_tuple: tuple[tuple[int, int], ...]) -> tuple[Move, ...] | None:
        nonlocal explored, memo_hits, failed_states, limit_reached
        if cancelled is not None and cancelled():
            limit_reached = "cancelled"
            return None
        if time.monotonic() - start >= timeout_seconds:
            limit_reached = "timeout"
            return None
        if explored >= node_limit:
            limit_reached = "node_limit"
            return None
        if occupancy_tuple in memo:
            memo_hits += 1
            return memo[occupancy_tuple]

        explored += 1
        state = BoardState(frozenset(occupancy_tuple))
        if state.marble_count() == 1:
            result = () if target is None or state.occupancy == frozenset({target}) else None
            memo[occupancy_tuple] = result
            if result is None:
                failed_states += 1
            return result

        for move in legal_moves(geometry, state):
            next_state = state.apply_move(geometry, move)
            solution = dfs(tuple(sorted(next_state.occupancy)))
            if limit_reached is not None:
                return None
            if solution is not None:
                result = (move,) + solution
                memo[occupancy_tuple] = result
                return result

        failed_states += 1
        memo[occupancy_tuple] = None
        return None

    solution = dfs(tuple(sorted(initial_state.occupancy)))
    completed = limit_reached is None
    duration = time.monotonic() - start
    metrics = SearchMetrics(
        explored_states=explored,
        memoization_hits=memo_hits,
        failed_states=failed_states,
        duration_seconds=duration,
        completed=completed,
        solution_found=solution is not None,
        optimality_established=False,
        limit_reached=limit_reached,
    )
    return SearchResult(solution, metrics)


def find_solution(
    geometry: BoardGeometry,
    state: BoardState,
) -> tuple[Move, ...] | None:
    """Compatibility wrapper; returns only a complete, non-limited search result."""
    result = search(geometry, state)
    return result.solution if result.metrics.completed else None


def find_solution_to_target(
    geometry: BoardGeometry,
    state: BoardState,
    target: tuple[int, int],
) -> tuple[Move, ...] | None:
    """Compatibility wrapper for target-aware search."""
    result = search(geometry, state, target=target)
    return result.solution if result.metrics.completed else None
