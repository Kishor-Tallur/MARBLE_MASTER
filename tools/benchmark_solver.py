"""Small reproducible solver benchmark."""

import tracemalloc
from engine.board import english_classic
from engine.state import BoardState
from solver.search import search


def main() -> None:
    geometry = english_classic()
    cases = (
        ("center-empty", BoardState.from_marble_count(geometry, {(3, 3)}), None),
        ("center-empty-target", BoardState.from_marble_count(geometry, {(3, 3)}), (3, 3)),
        ("one-marble", BoardState(frozenset({(3, 3)})), None),
        (
            "impossible-pair",
            BoardState(frozenset({(0, 2), (6, 4)})),
            None,
        ),
        (
            "low-marble-edge",
            BoardState(frozenset({(2, 3), (3, 3), (3, 4), (4, 3)})),
            None,
        ),
    )
    for name, state, target in cases:
        tracemalloc.start()
        result = search(geometry, state, target=target)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        metrics = result.metrics
        print(
            f"{name}: solution={result.solution is not None} "
            f"completed={metrics.completed} limit={metrics.limit_reached} "
            f"explored={metrics.explored_states} memo_hits={metrics.memoization_hits} "
            f"failed={metrics.failed_states} duration={metrics.duration_seconds:.6f}s "
            f"peak_traced_bytes={peak}"
        )


if __name__ == "__main__":
    main()
