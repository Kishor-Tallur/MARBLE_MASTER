"""Independent replay-based solution validation."""

from __future__ import annotations

from dataclasses import dataclass

from engine.board import BoardGeometry
from engine.state import BoardState, Move, legal_moves


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    initial_marble_count: int
    final_marble_count: int
    moves_replayed: int
    final_state: BoardState | None
    errors: tuple[str, ...]


def validate_solution(
    geometry: BoardGeometry,
    initial_state: BoardState,
    proposed_solution: tuple[Move, ...] | list[Move],
    *,
    target: tuple[int, int] | None = None,
    remaining_count: int = 1,
) -> ValidationResult:
    """Replay a proposed solution independently of solver internals."""
    errors: list[str] = []
    if isinstance(proposed_solution, (str, bytes)) or not isinstance(
        proposed_solution, (tuple, list)
    ):
        return ValidationResult(
            False,
            initial_state.marble_count(),
            initial_state.marble_count(),
            0,
            None,
            (f"Solution must be a tuple or list, got {type(proposed_solution).__name__}",),
        )
    if target is not None and not geometry.is_valid(target):
        errors.append(f"Target is not on the board: {target}")
    if remaining_count < 1:
        errors.append("remaining_count must be at least 1")
    try:
        if not isinstance(initial_state.occupancy, frozenset):
            errors.append("Initial state occupancy is not immutable")
            return ValidationResult(False, 0, 0, 0, None, tuple(errors))
        invalid = initial_state.occupancy - geometry.valid_positions
        if invalid:
            errors.append(f"Initial state contains invalid coordinates: {sorted(invalid)}")
    except Exception as exc:
        errors.append(f"Invalid initial state: {exc}")

    if errors:
        return ValidationResult(
            False,
            initial_state.marble_count() if hasattr(initial_state, "marble_count") else 0,
            initial_state.marble_count() if hasattr(initial_state, "marble_count") else 0,
            0,
            None,
            tuple(errors),
        )

    state = initial_state
    initial_count = state.marble_count()
    moves_replayed = 0
    for index, move in enumerate(proposed_solution):
        try:
            source, jumped, destination = move
        except (TypeError, ValueError):
            errors.append(f"Move {index}: malformed move {move!r}")
            break
        if not all(
            isinstance(position, tuple)
            and len(position) == 2
            and all(isinstance(value, int) and not isinstance(value, bool) for value in position)
            for position in (source, jumped, destination)
        ):
            errors.append(f"Move {index}: invalid coordinate type")
            break
        if not all(position in geometry.valid_positions for position in (source, jumped, destination)):
            errors.append(f"Move {index}: coordinate is off-board")
            break
        if move not in geometry.neighbors(source):
            errors.append(f"Move {index}: not an orthogonal two-hole jump")
            break
        if move not in legal_moves(geometry, state):
            errors.append(f"Move {index}: illegal in the replayed state")
            break

        previous_count = state.marble_count()
        state = state.apply_move(geometry, move)
        if state.marble_count() != previous_count - 1:
            errors.append(f"Move {index}: marble count did not decrease exactly once")
            break
        moves_replayed += 1

    if not errors:
        if state.marble_count() != remaining_count:
            errors.append(
                f"Final marble count is {state.marble_count()}, expected {remaining_count}"
            )
        if target is not None and state.occupancy != frozenset({target}):
            errors.append(f"Final occupancy {sorted(state.occupancy)} does not equal target {target}")

    return ValidationResult(
        not errors,
        initial_count,
        state.marble_count(),
        moves_replayed,
        state,
        tuple(errors),
    )
