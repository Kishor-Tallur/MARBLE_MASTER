"""Bitmask utilities for board states and moves."""

from __future__ import annotations

from engine.board import BoardGeometry, Point


def occupancy_mask(geometry: BoardGeometry, positions: frozenset[Point] | set[Point]) -> int:
    mask = 0
    indices = geometry.position_indices
    for position in positions:
        if position not in indices:
            raise ValueError(f"Position is not on {geometry.name}: {position}")
        mask |= 1 << indices[position]
    return mask


def occupied_positions(geometry: BoardGeometry, mask: int) -> frozenset[Point]:
    positions = geometry.indexed_positions
    return frozenset(
        position
        for index, position in enumerate(positions)
        if mask & (1 << index)
    )


def movement_masks(
    geometry: BoardGeometry,
) -> tuple[tuple[int, int, int], ...]:
    indices = geometry.position_indices
    return tuple(
        (
            1 << indices[source],
            1 << indices[jumped],
            1 << indices[destination],
        )
        for source in geometry.indexed_positions
        for _, jumped, destination in geometry.neighbors(source)
    )


def apply_move_mask(
    mask: int,
    source: int,
    jumped: int,
    destination: int,
    geometry: BoardGeometry | None = None,
) -> int:
    if source <= 0 or jumped <= 0 or destination <= 0:
        raise ValueError("Move masks must be positive single-bit masks")
    if source & (source - 1) or jumped & (jumped - 1) or destination & (destination - 1):
        raise ValueError("Move masks must contain exactly one bit")
    if source & jumped or source & destination or jumped & destination:
        raise ValueError("Move masks must identify distinct positions")
    if geometry is not None and (source, jumped, destination) not in movement_masks(geometry):
        raise ValueError("Move is not orthogonal or is not on the board")
    if mask & source == 0 or mask & jumped == 0 or mask & destination != 0:
        raise ValueError("Illegal bitboard move")
    return (mask & ~(source | jumped)) | destination
