"""Dependency and project environment diagnostics."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REQUIRED_FILES = (
    "main.py",
    "requirements.txt",
    "engine/board.py",
    "engine/state.py",
    "interface/app.py",
    "solver/search.py",
    "web/index.html",
    "web/game.js",
)


def check(label: str, ok: bool, detail: str) -> bool:
    status = "OK" if ok else "ERROR"
    print(f"[{status}] {label}: {detail}")
    return ok


def main() -> int:
    success = True
    success &= check(
        "Python",
        sys.version_info >= (3, 12),
        f"{sys.version.split()[0]} (required: 3.12+)",
    )

    for relative_path in REQUIRED_FILES:
        path = ROOT / relative_path
        success &= check(f"File {relative_path}", path.is_file(), str(path))

    try:
        pygame_version = importlib.metadata.version("pygame-ce")
        success &= check(
            "Pygame-ce",
            pygame_version == "2.5.8",
            f"{pygame_version} (required: 2.5.8)",
        )
    except importlib.metadata.PackageNotFoundError:
        success &= check("Pygame-ce", False, "pygame-ce is not installed")

    module_spec = importlib.util.find_spec("pygame")
    success &= check(
        "Pygame import",
        module_spec is not None,
        str(module_spec.origin) if module_spec else "not found",
    )

    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
