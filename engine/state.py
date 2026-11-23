"""Pure state and movement operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from engine.board import BoardGeometry, Point


Move = tuple[Point, Point, Point]


@dataclass(frozen=True)
class BoardState:
    """A marble occupancy bitmask keyed by board position."""

    occupancy: frozenset[Point]

    @classmethod
    def from_marble_count(
        cls,
        geometry: BoardGeometry,
        empty: Iterable[Point],
    ) -> "BoardState":
        empty_set = frozenset(empty)
        return cls(frozenset(geometry.valid_positions - empty_set))

    def marble_count(self) -> int:
        return len(self.occupancy)

    def can_move(self, move: Move) -> bool:
        source, jumped, destination = move
        return (
            source in self.occupancy
            and jumped in self.occupancy
            and destination not in self.occupancy
        )

    def apply_move(self, move: Move) -> "BoardState":
        if not self.can_move(move):
            raise ValueError("Illegal marble move")
        source, jumped, destination = move
        updated = set(self.occupancy)
        updated.remove(source)
        updated.remove(jumped)
        updated.add(destination)
        return BoardState(frozenset(updated))


def legal_moves(geometry: BoardGeometry, state: BoardState) -> tuple[Move, ...]:
    """Return every currently legal move."""
    moves: list[Move] = []
    for position in geometry.valid_positions:
        if position not in state.occupancy:
            continue
        for move in geometry.neighbors(position):
            if state.can_move(move):
                moves.append(move)
    return tuple(sorted(moves, key=lambda move: (move[0][0], move[0][1], move[2][0], move[2][1])))
