"""Deterministic reverse-generation utilities."""

from __future__ import annotations

import random
from dataclasses import dataclass

from engine.board import BoardGeometry
from engine.state import BoardState, Move


@dataclass(frozen=True)
class GeneratedPuzzle:
    start: BoardState
    solution: tuple[Move, ...]
    target: tuple[int, int]
    seed: int


def _reverse_moves(
    geometry: BoardGeometry,
    occupancy: frozenset[tuple[int, int]],
) -> tuple[Move, ...]:
    moves: list[Move] = []
    for source, jumped, destination in (
        move
        for position in geometry.indexed_positions
        for move in geometry.neighbors(position)
    ):
        if (
            destination in occupancy
            and source not in occupancy
            and jumped not in occupancy
        ):
            moves.append((source, jumped, destination))
    return tuple(moves)


def _reverse_move(
    geometry: BoardGeometry,
    occupancy: frozenset[tuple[int, int]],
    move: Move,
) -> frozenset[tuple[int, int]]:
    source, jumped, destination = move
    if not geometry.is_valid(source) or not geometry.is_valid(jumped) or not geometry.is_valid(destination):
        raise ValueError("Reverse move contains an invalid position")
    if destination not in occupancy or source in occupancy or jumped in occupancy:
        raise ValueError("Illegal reverse move")
    updated = set(occupancy)
    updated.remove(destination)
    updated.add(source)
    updated.add(jumped)
    return frozenset(updated)


def generate_reverse_puzzle(
    geometry: BoardGeometry,
    *,
    target: tuple[int, int],
    marble_count: int,
    seed: int,
) -> GeneratedPuzzle:
    """Generate a puzzle by reversing legal moves from a goal position."""
    if not geometry.is_valid(target):
        raise ValueError(f"Invalid target position: {target}")
    if not 1 <= marble_count <= geometry.hole_count:
        raise ValueError("marble_count is outside the board capacity")

    rng = random.Random(seed)
    occupancy = frozenset({target})
    reverse_sequence: list[Move] = []
    while len(occupancy) < marble_count:
        candidates = _reverse_moves(geometry, occupancy)
        candidates = tuple(
            move for move in candidates
            if not reverse_sequence or move != reverse_sequence[-1]
        )
        if not candidates:
            raise RuntimeError("Reverse generation reached a dead end")
        move = rng.choice(candidates)
        occupancy = _reverse_move(geometry, occupancy, move)
        reverse_sequence.append(move)

    forward_solution = tuple(reversed(reverse_sequence))
    replay = BoardState(occupancy)
    for move in forward_solution:
        replay = replay.apply_move(geometry, move)
    if replay.occupancy != frozenset({target}):
        raise RuntimeError("Generated reverse sequence does not reach the target")

    return GeneratedPuzzle(BoardState(occupancy), forward_solution, target, seed)
