"""Reusable campaign-manifest structural and solver validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from engine.board import (
    diamond_grid,
    english_classic,
    fortress_grid,
    mini_cross,
    triangle_grid,
)
from engine.state import BoardState
from solver.search import search
from solver.solution_validator import validate_solution


GEOMETRIES = {
    "english_classic": english_classic,
    "mini_cross": mini_cross,
    "diamond": diamond_grid,
    "triangle": triangle_grid,
    "fortress": fortress_grid,
}


def validate_manifest(
    levels: list[dict],
    *,
    timeout_seconds: float = 30.0,
    node_limit: int = 250000,
) -> list[str]:
    errors: list[str] = []
    ids: set[str] = set()
    starts: set[str] = set()
    for index, level in enumerate(levels):
        label = f"level[{index}]"
        level_id = level.get("id")
        if not isinstance(level_id, str) or not level_id:
            errors.append(f"{label}: missing ID")
        elif level_id in ids:
            errors.append(f"{label}: duplicate ID {level_id}")
        else:
            ids.add(level_id)
        if "seed" not in level:
            errors.append(f"{label}: missing seed")

        geometry_name = level.get("geometry")
        factory = GEOMETRIES.get(geometry_name)
        if factory is None:
            errors.append(f"{label}: invalid geometry {geometry_name!r}")
            continue
        geometry = factory()
        raw_start = level.get("starting_positions")
        if not isinstance(raw_start, list):
            errors.append(f"{label}: starting_positions must be a list")
            continue
        try:
            positions = {tuple(point) for point in raw_start}
        except (TypeError, ValueError):
            errors.append(f"{label}: malformed starting positions")
            continue
        if any(
            not isinstance(point, tuple)
            or len(point) != 2
            or not all(isinstance(value, int) for value in point)
            for point in positions
        ):
            errors.append(f"{label}: invalid starting position format")
            continue
        invalid = positions - geometry.valid_positions
        if invalid:
            errors.append(f"{label}: starting positions off geometry: {sorted(invalid)}")
            continue

        start_key = ",".join(sorted(f"{row}:{col}" for row, col in positions))
        if start_key in starts:
            errors.append(f"{label}: duplicate starting positions")
        else:
            starts.add(start_key)

        target = level.get("target")
        target_point = tuple(target) if isinstance(target, list) and len(target) == 2 else None
        if target is not None and (
            target_point is None
            or target_point not in geometry.valid_positions
        ):
            errors.append(f"{label}: invalid target")
            continue

        state = BoardState(frozenset(positions))
        result = search(
            geometry,
            state,
            target=target_point,
            timeout_seconds=timeout_seconds,
            node_limit=node_limit,
        )
        if not result.metrics.completed:
            errors.append(
                f"{label}: search interrupted: {result.metrics.limit_reached}"
            )
        elif not result.metrics.solution_found:
            errors.append(f"{label}: unsolvable position")
        elif result.solution is not None:
            validation = validate_solution(
                geometry,
                state,
                result.solution,
                target=target_point,
                remaining_count=level.get("final_marble_count", 1),
            )
            if not validation.valid:
                errors.append(f"{label}: invalid solution replay: {validation.errors}")

        supplied = level.get("solution")
        if supplied is not None:
            moves = tuple(tuple(tuple(point) for point in move) for move in supplied)
            validation = validate_solution(
                geometry,
                state,
                moves,
                target=target_point,
                remaining_count=level.get("final_marble_count", 1),
            )
            if not validation.valid:
                errors.append(f"{label}: supplied solution replay failed: {validation.errors}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--node-limit", type=int, default=250000)
    args = parser.parse_args()
    path = Path(args.manifest)
    data = json.loads(path.read_text(encoding="utf-8"))
    levels = data if isinstance(data, list) else data.get("levels")
    if not isinstance(levels, list):
        print("Manifest: 'levels' must be a list")
        return 1
    errors = validate_manifest(
        levels,
        timeout_seconds=args.timeout,
        node_limit=args.node_limit,
    )
    if errors:
        print("INVALID")
        for error in errors:
            print(error)
        return 1
    print(f"VALID {len(levels)} levels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
