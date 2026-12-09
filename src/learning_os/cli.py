"""CLI entry point for the Personal LLM Learning OS."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from learning_os import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="learn",
        description=(
            "Personal LLM Learning OS CLI for validation, wiki indexing, and review scheduling."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the learn CLI and return a process exit code."""
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
