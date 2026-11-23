"""Application entry point for Marble Masters."""

from __future__ import annotations

import argparse

from interface.app import GameApplication


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Play Marble Masters.")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="render one frame without opening a game window, then exit",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    application = GameApplication(headless=args.headless)
    application.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

