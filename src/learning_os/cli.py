"""CLI entry point for the Personal LLM Learning OS."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from learning_os import __version__
from learning_os.validator import validate_repo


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

    subparsers = parser.add_subparsers(dest="command")

    validate_parser = subparsers.add_parser(
        "validate",
        help="Run deterministic schema, DAG, wiki index, link, and public-safety checks.",
    )
    validate_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )
    validate_parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit validation report as JSON.",
    )

    return parser


def _cmd_validate(root: Path, *, as_json: bool) -> int:
    report = validate_repo(root)
    if as_json:
        print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False))
    elif report.ok:
        print(
            f"OK: validation passed ({report.error_count} errors, {report.warning_count} warnings)"
        )
    else:
        for issue in report.issues:
            print(f"[{issue.severity.upper()}] {issue.code} ({issue.path}): {issue.message}")
        print(f"FAILED: {report.error_count} error(s), {report.warning_count} warning(s)")
    return 0 if report.ok else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the learn CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate":
        return _cmd_validate(args.root, as_json=args.as_json)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
