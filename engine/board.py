"""Board geometry for traditional orthogonal marble solitaire."""

from __future__ import annotations

from dataclasses import dataclass


Point = tuple[int, int]


@dataclass(frozen=True)
class BoardGeometry:
    """Immutable coordinate geometry for a connected rectangular board."""

    name: str
    valid_positions: frozenset[Point]

    @property
    def hole_count(self) -> int:
        return len(self.valid_positions)

    def is_valid(self, position: Point) -> bool:
        return position in self.valid_positions

    def neighbors(self, position: Point) -> tuple[tuple[Point, Point, Point], ...]:
        row, col = position
        moves: list[tuple[Point, Point, Point]] = []
        for row_delta, col_delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            jumped = (row + row_delta, col + col_delta)
            destination = (row + 2 * row_delta, col + 2 * col_delta)
            if (
                jumped in self.valid_positions
                and destination in self.valid_positions
            ):
                moves.append((position, jumped, destination))
        return tuple(moves)


def english_classic() -> BoardGeometry:
    """The traditional 33-hole English cross."""
    positions = frozenset(
        (row, col)
        for row in range(7)
        for col in range(7)
        if (2 <= row <= 4 or 2 <= col <= 4)
    )
    return BoardGeometry("English Classic", positions)

