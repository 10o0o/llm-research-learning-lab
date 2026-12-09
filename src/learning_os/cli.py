"""CLI entry point for the Personal LLM Learning OS."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any, cast

from pydantic import ValidationError

from learning_os import __version__
from learning_os.models import (
    ConceptCategory,
    ConceptFrontmatter,
    CurriculumPlan,
    LearnerProfile,
    LearningState,
    MasteryLevel,
)
from learning_os.parser import (
    ParseError,
    dump_markdown_frontmatter,
    load_yaml_file,
    parse_markdown_frontmatter,
)
from learning_os.scheduler import (
    ReviewOutcome,
    compute_next_interval_days,
    compute_next_review_date,
    get_due_reviews,
    next_mastery_for_outcome,
)
from learning_os.validator import validate_repo
from learning_os.wiki import (
    MASTERY_LEVELS,
    WIKI_CATEGORIES,
    find_concept_file,
    load_wiki_concepts,
    sync_wiki_index,
)


def _parse_iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid ISO date '{value}'; expected YYYY-MM-DD"
        ) from exc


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

    # validate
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

    # sync-index
    sync_parser = subparsers.add_parser(
        "sync-index",
        help="Deterministically regenerate wiki/index.md from wiki frontmatter.",
    )
    sync_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )

    # review-due
    due_parser = subparsers.add_parser(
        "review-due",
        help="List wiki concepts due for spaced-repetition review.",
    )
    due_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )
    due_parser.add_argument(
        "--date",
        dest="as_of",
        type=_parse_iso_date,
        default=None,
        help="Reference date in YYYY-MM-DD format (default: today).",
    )
    due_parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit due reviews as JSON.",
    )

    # status
    status_parser = subparsers.add_parser(
        "status",
        help="Show a concise Learning OS dashboard for the current session.",
    )
    status_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )
    status_parser.add_argument(
        "--date",
        dest="as_of",
        type=_parse_iso_date,
        default=None,
        help="Reference date in YYYY-MM-DD format (default: today).",
    )
    status_parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit status dashboard as JSON.",
    )

    # new-concept
    new_parser = subparsers.add_parser(
        "new-concept",
        help="Scaffold a new wiki concept note with valid frontmatter and sync wiki/index.md.",
    )
    new_parser.add_argument(
        "id",
        help="Kebab-case concept identifier (e.g. cross-entropy-loss).",
    )
    new_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )
    new_parser.add_argument(
        "--title",
        default=None,
        help="Human-readable concept title (default: Title Case derived from id).",
    )
    new_parser.add_argument(
        "--category",
        choices=WIKI_CATEGORIES,
        default="concepts",
        help="Wiki category directory (default: concepts).",
    )
    new_parser.add_argument(
        "--summary",
        default=None,
        help="One-line summary (<= 160 chars).",
    )
    new_parser.add_argument(
        "--prerequisite",
        dest="prerequisites",
        action="append",
        default=[],
        help="Prerequisite concept ID (repeatable).",
    )
    new_parser.add_argument(
        "--mastery",
        choices=MASTERY_LEVELS,
        default="unseen",
        help="Initial mastery level (default: unseen).",
    )
    new_parser.add_argument(
        "--confidence",
        type=int,
        choices=(1, 2, 3, 4, 5),
        default=1,
        help="Initial confidence 1..5 (default: 1).",
    )
    new_parser.add_argument(
        "--next-review",
        type=_parse_iso_date,
        default=None,
        help="Optional initial next_review date (YYYY-MM-DD).",
    )
    new_parser.add_argument(
        "--lab-ref",
        dest="lab_refs",
        action="append",
        default=[],
        help="Relative lab path reference (repeatable).",
    )
    new_parser.add_argument(
        "--source",
        dest="sources",
        action="append",
        default=[],
        help="Reference source (repeatable).",
    )

    # record-review
    review_parser = subparsers.add_parser(
        "record-review",
        help=(
            "Record a Feynman review outcome, update schedule/frontmatter, and sync wiki/index.md."
        ),
    )
    review_parser.add_argument(
        "id",
        help="Kebab-case concept identifier to update.",
    )
    review_parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory).",
    )
    review_parser.add_argument(
        "--outcome",
        choices=("fail", "partial", "pass"),
        required=True,
        help="Review outcome determining the next spaced-repetition interval.",
    )
    review_parser.add_argument(
        "--date",
        dest="review_date",
        type=_parse_iso_date,
        default=None,
        help="Review date in YYYY-MM-DD format (default: today).",
    )
    review_parser.add_argument(
        "--mastery",
        choices=MASTERY_LEVELS,
        default=None,
        help="Explicit mastery level override.",
    )
    review_parser.add_argument(
        "--confidence",
        type=int,
        choices=(1, 2, 3, 4, 5),
        default=None,
        help="Updated confidence score 1..5.",
    )
    review_parser.add_argument(
        "--add-misconception",
        dest="add_misconceptions",
        action="append",
        default=[],
        help="Append a misconception note (repeatable).",
    )
    review_parser.add_argument(
        "--clear-misconception",
        dest="clear_misconceptions",
        action="append",
        default=[],
        help="Remove a resolved misconception matching this text (repeatable).",
    )
    review_parser.add_argument(
        "--clear-all-misconceptions",
        action="store_true",
        help="Clear all existing misconceptions before applying --add-misconception.",
    )
    review_parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit updated review record as JSON.",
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


def _cmd_sync_index(root: Path) -> int:
    try:
        _, count = sync_wiki_index(root)
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: failed to sync wiki/index.md: {exc}", file=sys.stderr)
        return 1
    print(f"Synced wiki/index.md ({count} concepts)")
    return 0


def _cmd_review_due(root: Path, *, as_of: date, as_json: bool) -> int:
    try:
        entries = load_wiki_concepts(root)
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: failed to load wiki concepts: {exc}", file=sys.stderr)
        return 1

    due = get_due_reviews([fm for _, fm in entries], as_of=as_of)
    if as_json:
        payload = {
            "as_of": as_of.isoformat(),
            "count": len(due),
            "due": [item.model_dump(mode="json") for item in due],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if not due:
        print(f"No reviews due as of {as_of.isoformat()}.")
        return 0

    print(f"Due reviews as of {as_of.isoformat()} ({len(due)}):")
    for item in due:
        overdue_label = f"+{item.overdue_days}d overdue" if item.overdue_days > 0 else "due today"
        misconception_note = (
            f", {len(item.misconceptions)} misconception(s)" if item.misconceptions else ""
        )
        print(
            f"- {item.id} [{item.mastery}] ({overdue_label}, next={item.next_review.isoformat()}"
            f"{misconception_note}) -> {item.path}"
        )
    return 0


def _cmd_status(root: Path, *, as_of: date, as_json: bool) -> int:
    try:
        profile = load_yaml_file(root / "profile.yaml", LearnerProfile)
        state = load_yaml_file(root / "state.yaml", LearningState)
        plan = load_yaml_file(root / "curriculum" / "plan.yaml", CurriculumPlan)
        entries = load_wiki_concepts(root)
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: failed to load repository state: {exc}", file=sys.stderr)
        return 1

    concepts = [fm for _, fm in entries]
    due = get_due_reviews(concepts, as_of=as_of)

    phase_title = state.active_phase
    module_title = state.active_module
    module_status = "unknown"
    for phase in plan.phases:
        if phase.id == state.active_phase:
            phase_title = phase.title
        for module in phase.modules:
            if module.id == state.active_module:
                module_title = module.title
                module_status = module.status

    mastery_counts: dict[str, int] = {level: 0 for level in MASTERY_LEVELS}
    active_misconceptions: list[dict[str, str]] = []
    for concept in sorted(concepts, key=lambda c: c.id):
        mastery_counts[concept.mastery] += 1
        for misconception in concept.misconceptions:
            active_misconceptions.append({"concept_id": concept.id, "misconception": misconception})

    top_due = due[:5]
    payload: dict[str, Any] = {
        "as_of": as_of.isoformat(),
        "north_star": profile.north_star,
        "updated_at": state.updated_at.isoformat(),
        "active_phase": {"id": state.active_phase, "title": phase_title},
        "active_module": {
            "id": state.active_module,
            "title": module_title,
            "status": module_status,
        },
        "active_lab": state.active_lab,
        "next_action": state.next_action,
        "blocked_on": list(state.blocked_on),
        "mastery_distribution": {
            "total": len(concepts),
            "counts": mastery_counts,
        },
        "due_count": len(due),
        "top_due_reviews": [item.model_dump(mode="json") for item in top_due],
        "active_misconceptions": active_misconceptions,
    }

    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    mastery_line = " | ".join(
        [f"total={len(concepts)}"] + [f"{lvl}={mastery_counts[lvl]}" for lvl in MASTERY_LEVELS]
    )
    lines: list[str] = [
        f"Learning OS Status ({as_of.isoformat()})",
        f"North Star: {profile.north_star}",
        f"Active Phase: {state.active_phase} ({phase_title})",
        f"Active Module: {state.active_module} ({module_title}) [{module_status}]",
        f"Active Lab: {state.active_lab or '-'}",
        f"Next Action: {state.next_action}",
    ]
    if state.blocked_on:
        lines.append(f"Blocked On: {', '.join(state.blocked_on)}")
    lines.extend(["", f"Mastery: {mastery_line}", ""])

    if top_due:
        lines.append(f"Top Due Reviews ({len(due)} total):")
        for item in top_due:
            overdue_tag = f"+{item.overdue_days}d" if item.overdue_days > 0 else "today"
            lines.append(f"  - {item.id} [{item.mastery}] ({overdue_tag}, {item.next_review})")
    else:
        lines.append("Top Due Reviews: none")

    lines.append("")
    if active_misconceptions:
        shown = active_misconceptions[:5]
        lines.append(f"Active Misconceptions ({len(active_misconceptions)} total):")
        for entry in shown:
            lines.append(f"  - [{entry['concept_id']}] {entry['misconception']}")
    else:
        lines.append("Active Misconceptions: none")

    print("\n".join(lines))
    return 0


def _cmd_new_concept(args: argparse.Namespace) -> int:
    root: Path = args.root
    concept_id: str = args.id
    category = cast(ConceptCategory, args.category)

    existing = find_concept_file(root, concept_id)
    if existing is not None:
        print(
            f"ERROR: concept '{concept_id}' already exists at {existing.relative_to(root)}",
            file=sys.stderr,
        )
        return 1

    title: str = args.title or " ".join(part.capitalize() for part in concept_id.split("-"))
    summary: str = args.summary or f"Core notes on {title}."

    try:
        frontmatter = ConceptFrontmatter(
            id=concept_id,
            title=title,
            category=category,
            summary=summary,
            prerequisites=list(args.prerequisites),
            mastery=cast(MasteryLevel, args.mastery),
            confidence=args.confidence,
            last_reviewed=None,
            next_review=args.next_review,
            misconceptions=[],
            lab_refs=list(args.lab_refs),
            sources=list(args.sources),
        )
    except ValidationError as exc:
        print(f"ERROR: invalid concept metadata: {exc}", file=sys.stderr)
        return 1

    body = (
        f"\n# {frontmatter.title}\n\n"
        "## Intuition\n\n"
        "## Formalism & Shapes\n\n"
        "## Implementation Notes\n\n"
        "## Misconceptions & Checks\n"
    )
    target = root / "wiki" / frontmatter.category / f"{frontmatter.id}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dump_markdown_frontmatter(frontmatter, body), encoding="utf-8")

    try:
        _, count = sync_wiki_index(root)
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: concept created but failed to sync wiki/index.md: {exc}", file=sys.stderr)
        return 1

    print(
        f"Created {target.relative_to(root).as_posix()} and synced wiki/index.md ({count} concepts)"
    )
    return 0


def _cmd_record_review(args: argparse.Namespace) -> int:
    root: Path = args.root
    concept_id: str = args.id
    outcome = cast(ReviewOutcome, args.outcome)
    review_date: date = args.review_date or date.today()

    concept_path = find_concept_file(root, concept_id)
    if concept_path is None:
        print(f"ERROR: concept '{concept_id}' not found under wiki/", file=sys.stderr)
        return 1

    try:
        frontmatter, body = parse_markdown_frontmatter(
            concept_path.read_text(encoding="utf-8"),
            ConceptFrontmatter,
        )
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: failed to read concept '{concept_id}': {exc}", file=sys.stderr)
        return 1

    interval_days = compute_next_interval_days(
        outcome,
        last_reviewed=frontmatter.last_reviewed,
        next_review=frontmatter.next_review,
    )
    next_review = compute_next_review_date(
        outcome,
        review_date=review_date,
        last_reviewed=frontmatter.last_reviewed,
        next_review=frontmatter.next_review,
    )

    if args.mastery is not None:
        updated_mastery = cast(MasteryLevel, args.mastery)
    else:
        updated_mastery = next_mastery_for_outcome(
            frontmatter.mastery,
            outcome,
            next_interval_days=interval_days,
        )

    updated_confidence = args.confidence if args.confidence is not None else frontmatter.confidence

    misconceptions = [] if args.clear_all_misconceptions else list(frontmatter.misconceptions)
    if args.clear_misconceptions:
        to_clear = set(args.clear_misconceptions)
        misconceptions = [m for m in misconceptions if m not in to_clear]
    for item in args.add_misconceptions:
        if item not in misconceptions:
            misconceptions.append(item)

    updated_fm = ConceptFrontmatter.model_validate(
        {
            **frontmatter.model_dump(mode="python"),
            "mastery": updated_mastery,
            "confidence": updated_confidence,
            "last_reviewed": review_date,
            "next_review": next_review,
            "misconceptions": misconceptions,
        }
    )

    concept_path.write_text(dump_markdown_frontmatter(updated_fm, body), encoding="utf-8")

    try:
        sync_wiki_index(root)
    except (OSError, ParseError, ValidationError) as exc:
        print(f"ERROR: updated concept but failed to sync wiki/index.md: {exc}", file=sys.stderr)
        return 1

    result_payload = {
        "id": updated_fm.id,
        "outcome": outcome,
        "interval_days": interval_days,
        "last_reviewed": review_date.isoformat(),
        "next_review": next_review.isoformat(),
        "mastery": updated_fm.mastery,
        "confidence": updated_fm.confidence,
        "misconceptions": list(updated_fm.misconceptions),
    }

    if args.as_json:
        print(json.dumps(result_payload, indent=2, ensure_ascii=False))
    else:
        print(
            f"Recorded {outcome} review for {updated_fm.id}: "
            f"mastery={updated_fm.mastery}, confidence={updated_fm.confidence}, "
            f"next_review={next_review.isoformat()} (+{interval_days}d)"
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the learn CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate":
        return _cmd_validate(args.root, as_json=args.as_json)
    if args.command == "sync-index":
        return _cmd_sync_index(args.root)
    if args.command == "review-due":
        as_of: date = args.as_of or date.today()
        return _cmd_review_due(args.root, as_of=as_of, as_json=args.as_json)
    if args.command == "status":
        as_of_status: date = args.as_of or date.today()
        return _cmd_status(args.root, as_of=as_of_status, as_json=args.as_json)
    if args.command == "new-concept":
        return _cmd_new_concept(args)
    if args.command == "record-review":
        return _cmd_record_review(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
