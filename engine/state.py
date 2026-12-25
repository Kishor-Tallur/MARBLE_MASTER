"""Pure state and movement operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from engine.board import BoardGeometry, Point


Move = tuple[Point, Point, Point]


@dataclass(frozen=True)
class BoardState:
    """Immutable occupancy for a board."""

    occupancy: frozenset[Point]

    def __post_init__(self) -> None:
        if not isinstance(self.occupancy, frozenset):
            raise TypeError("BoardState occupancy must be a frozenset")
        for position in self.occupancy:
            if (
                not isinstance(position, tuple)
                or len(position) != 2
                or not all(isinstance(value, int) and not isinstance(value, bool) for value in position)
            ):
                raise ValueError(f"Invalid board coordinate: {position}")

    @classmethod
    def from_marble_count(
        cls,
        geometry: BoardGeometry,
        empty: Iterable[Point],
    ) -> "BoardState":
        empty_set = frozenset(empty)
        invalid_empty = empty_set - geometry.valid_positions
        if invalid_empty:
            raise ValueError(f"Empty positions are not on {geometry.name}: {sorted(invalid_empty)}")
        return cls(frozenset(geometry.valid_positions - empty_set))

    def marble_count(self) -> int:
        return len(self.occupancy)

    def can_move(self, geometry: BoardGeometry, move: Move) -> bool:
        try:
            source, jumped, destination = move
        except (TypeError, ValueError):
            return False
        if not all(
            isinstance(position, tuple)
            and len(position) == 2
            and all(isinstance(value, int) and not isinstance(value, bool) for value in position)
            for position in (source, jumped, destination)
        ):
            return False
        if not all(position in geometry.valid_positions for position in (source, jumped, destination)):
            return False
        if move not in geometry.neighbors(source):
            return False
        return (
            source in self.occupancy
            and jumped in self.occupancy
            and destination not in self.occupancy
            and not (self.occupancy - geometry.valid_positions)
        )

    def apply_move(self, geometry: BoardGeometry, move: Move) -> "BoardState":
        if not self.can_move(geometry, move):
            raise ValueError("Illegal marble move")
        source, jumped, destination = move
        updated = set(self.occupancy)
        updated.remove(source)
        updated.remove(jumped)
        updated.add(destination)
        return BoardState(frozenset(updated))


def legal_moves(geometry: BoardGeometry, state: BoardState) -> tuple[Move, ...]:
    """Return every currently legal move."""
    invalid_occupancy = state.occupancy - geometry.valid_positions
    if invalid_occupancy:
        raise ValueError(
            f"Board state contains positions not on {geometry.name}: {sorted(invalid_occupancy)}"
        )
    moves: list[Move] = []
    for position in geometry.valid_positions:
        if position not in state.occupancy:
            continue
        for move in geometry.neighbors(position):
            if state.can_move(geometry, move):
                moves.append(move)
    return tuple(sorted(moves, key=lambda move: (move[0][0], move[0][1], move[2][0], move[2][1])))
