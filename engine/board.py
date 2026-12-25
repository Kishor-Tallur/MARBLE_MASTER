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

    @property
    def indexed_positions(self) -> tuple[Point, ...]:
        """Positions with a stable, deterministic index for bitboard encoding."""
        return tuple(sorted(self.valid_positions))

    @property
    def position_indices(self) -> dict[Point, int]:
        return {
            position: index
            for index, position in enumerate(self.indexed_positions)
        }

    def position_to_index(self, position: Point) -> int:
        if not self.is_valid(position):
            raise ValueError(f"Invalid board position: {position}")
        return self.position_indices[position]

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


def mini_cross() -> BoardGeometry:
    """A compact 17-hole cross for introductory levels."""
    positions = frozenset(
        (row, col)
        for row in range(5)
        for col in range(5)
        if (1 <= row <= 3 or 1 <= col <= 3)
        and not (row in (1, 3) and col in (1, 3))
    )
    return BoardGeometry("Mini Cross", positions)


def diamond_grid() -> BoardGeometry:
    """A 13-hole diamond grid."""
    positions = frozenset(
        (row, col)
        for row in range(5)
        for col in range(5)
        if abs(row - 2) + abs(col - 2) <= 2
    )
    return BoardGeometry("Diamond Grid", positions)


def triangle_grid() -> BoardGeometry:
    """A 15-hole right-aligned triangular grid."""
    positions = frozenset(
        (row, col)
        for row in range(5)
        for col in range(5)
        if col <= row
    )
    return BoardGeometry("Triangle Grid", positions)


def fortress_grid() -> BoardGeometry:
    """A 29-hole plus/fortress board with cut corners."""
    positions = frozenset(
        (row, col)
        for row in range(7)
        for col in range(7)
        if (2 <= row <= 4 or 2 <= col <= 4)
        and not (row in (2, 4) and col in (2, 4))
    )
    return BoardGeometry("Fortress Grid", positions)

