"""Deterministic spaced repetition scheduler and due-review prioritization."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
from typing import Literal

from learning_os.models import ConceptCategory, ConceptFrontmatter, MasteryLevel, StrictModel

ReviewOutcome = Literal["fail", "partial", "pass"]

PASS_INTERVALS: tuple[int, ...] = (3, 7, 14, 30, 60)

MASTERY_RANK: dict[MasteryLevel, int] = {
    "unseen": 0,
    "exposed": 1,
    "implemented": 2,
    "explained": 3,
    "solid": 4,
}


class DueReviewItem(StrictModel):
    """A concept due for review as of a given date."""

    id: str
    title: str
    category: ConceptCategory
    path: str
    mastery: MasteryLevel
    confidence: int
    last_reviewed: date | None
    next_review: date
    overdue_days: int
    misconceptions: list[str]


def compute_next_interval_days(
    outcome: ReviewOutcome,
    *,
    last_reviewed: date | None = None,
    next_review: date | None = None,
) -> int:
    """Compute the deterministic next review interval in days.

    Rules:
    - fail -> +1d
    - partial -> +3d
    - pass -> 3 -> 7 -> 14 -> 30 -> 60d progression based on previous interval
    """
    if outcome == "fail":
        return 1
    if outcome == "partial":
        return 3

    if last_reviewed is None or next_review is None:
        return PASS_INTERVALS[0]

    prev_interval = (next_review - last_reviewed).days
    if prev_interval < PASS_INTERVALS[0]:
        return PASS_INTERVALS[0]

    for step in PASS_INTERVALS:
        if step > prev_interval:
            return step
    return PASS_INTERVALS[-1]


def compute_next_review_date(
    outcome: ReviewOutcome,
    *,
    review_date: date,
    last_reviewed: date | None = None,
    next_review: date | None = None,
) -> date:
    """Compute the next review date for a given review outcome."""
    interval_days = compute_next_interval_days(
        outcome,
        last_reviewed=last_reviewed,
        next_review=next_review,
    )
    return review_date + timedelta(days=interval_days)


def next_mastery_for_outcome(
    current: MasteryLevel,
    outcome: ReviewOutcome,
    *,
    next_interval_days: int,
) -> MasteryLevel:
    """Determine default mastery level transition when --mastery is not explicitly provided."""
    if outcome == "pass":
        if current in ("unseen", "exposed", "implemented"):
            return "explained"
        if current == "explained" and next_interval_days >= 14:
            return "solid"
        return current
    if outcome == "partial":
        if current == "unseen":
            return "exposed"
        if current == "solid":
            return "explained"
        return current
    # outcome == "fail"
    if current == "unseen":
        return "exposed"
    if current in ("explained", "solid"):
        return "implemented"
    return current


def get_due_reviews(
    concepts: Sequence[ConceptFrontmatter],
    *,
    as_of: date,
) -> list[DueReviewItem]:
    """Return due concepts (next_review <= as_of) sorted by priority.

    Sort order:
    1. overdue_days descending
    2. lowest mastery first
    3. misconceptions count descending
    4. concept id ascending (deterministic tie-breaker)
    """
    due: list[DueReviewItem] = []
    for concept in concepts:
        if concept.next_review is None or concept.next_review > as_of:
            continue
        overdue_days = (as_of - concept.next_review).days
        due.append(
            DueReviewItem(
                id=concept.id,
                title=concept.title,
                category=concept.category,
                path=f"wiki/{concept.category}/{concept.id}.md",
                mastery=concept.mastery,
                confidence=concept.confidence,
                last_reviewed=concept.last_reviewed,
                next_review=concept.next_review,
                overdue_days=overdue_days,
                misconceptions=list(concept.misconceptions),
            )
        )

    due.sort(
        key=lambda item: (
            -item.overdue_days,
            MASTERY_RANK[item.mastery],
            -len(item.misconceptions),
            item.id,
        )
    )
    return due
