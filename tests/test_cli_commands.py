"""Tests for US-004 spaced repetition scheduler and learner CLI subcommands."""

from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from learning_os.cli import main as cli_main
from learning_os.models import ConceptFrontmatter
from learning_os.parser import dump_markdown_frontmatter, parse_markdown_frontmatter
from learning_os.scheduler import compute_next_interval_days, compute_next_review_date
from learning_os.validator import validate_repo


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _make_concept(
    concept_id: str,
    *,
    title: str | None = None,
    category: str = "concepts",
    summary: str = "Core concept summary.",
    prerequisites: list[str] | None = None,
    mastery: str = "unseen",
    confidence: int = 1,
    last_reviewed: date | None = None,
    next_review: date | None = None,
    misconceptions: list[str] | None = None,
    lab_refs: list[str] | None = None,
    sources: list[str] | None = None,
) -> ConceptFrontmatter:
    return ConceptFrontmatter.model_validate(
        {
            "id": concept_id,
            "title": title or concept_id.replace("-", " ").title(),
            "category": category,
            "summary": summary,
            "prerequisites": prerequisites or [],
            "mastery": mastery,
            "confidence": confidence,
            "last_reviewed": last_reviewed,
            "next_review": next_review,
            "misconceptions": misconceptions or [],
            "lab_refs": lab_refs or [],
            "sources": sources or [],
        }
    )


def _write_concept(
    repo: Path,
    concept: ConceptFrontmatter,
    body: str = "\n# Notes\n\nDetailed explanation body.\n",
) -> Path:
    path = repo / "wiki" / concept.category / f"{concept.id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_markdown_frontmatter(concept, body), encoding="utf-8")
    return path


def _create_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    (repo / ".gitignore").write_text("/private\n.env\n*.pt\n", encoding="utf-8")
    (repo / "profile.yaml").write_text(
        "\n".join(
            [
                "north_star: LLM Core & Research Engineer",
                "background: Software engineer",
                "hardware: RTX 5060 Laptop 8GB",
                "weekly_hours: 12",
                "tutor_style: balanced",
                "public_repo: true",
                "preferences:",
                "  - Intuition before math",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (repo / "curriculum").mkdir(parents=True, exist_ok=True)
    (repo / "curriculum" / "plan.yaml").write_text(
        "\n".join(
            [
                "track_name: LLM Core & Research",
                "phases:",
                "  - id: phase-1-foundations",
                "    title: Foundations",
                "    goal: Build autograd and MLP from scratch",
                "    modules:",
                "      - id: p1-m1-autograd",
                "        title: Scalar Autograd",
                "        status: active",
                "        primary_source: Karpathy micrograd",
                "        lab_dir: labs/01-foundations",
                "        target_concepts:",
                "          - autograd",
                "          - backpropagation",
                "        definition_of_done: Implement Value and pass gradient check",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (repo / "state.yaml").write_text(
        "\n".join(
            [
                "updated_at: 2026-12-09",
                "active_phase: phase-1-foundations",
                "active_module: p1-m1-autograd",
                "active_lab: labs/01-foundations",
                "next_action: Implement Value.backward and verify with finite differences",
                "blocked_on: []",
                "recent_focus:",
                "  - autograd",
                "pending_reviews:",
                "  - autograd",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (repo / "labs" / "01-foundations").mkdir(parents=True, exist_ok=True)
    (repo / "labs" / "01-foundations" / "README.md").write_text("# Lab 01\n", encoding="utf-8")

    concepts = [
        _make_concept(
            "autograd",
            title="Autograd",
            category="concepts",
            summary="Reverse-mode automatic differentiation over scalar DAGs.",
            mastery="implemented",
            confidence=3,
            last_reviewed=date(2026, 12, 1),
            next_review=date(2026, 12, 4),
            misconceptions=["Confused local grad accumulation on fan-out nodes"],
            lab_refs=["labs/01-foundations/README.md"],
        ),
        _make_concept(
            "backpropagation",
            title="Backpropagation",
            category="concepts",
            summary="Chain rule applied in reverse topological order.",
            prerequisites=["autograd"],
            mastery="exposed",
            confidence=2,
            last_reviewed=date(2026, 12, 1),
            next_review=date(2026, 12, 4),
            misconceptions=[
                "Forgot to zero gradients between steps",
                "Topological sort order reversed",
            ],
        ),
        _make_concept(
            "gradient-clipping",
            title="Gradient Clipping",
            category="patterns",
            summary="Rescale gradient norm to prevent exploding updates.",
            mastery="explained",
            confidence=4,
            last_reviewed=date(2026, 12, 6),
            next_review=date(2026, 12, 9),
        ),
        _make_concept(
            "silent-broadcasting",
            title="Silent Broadcasting Bug",
            category="pitfalls",
            summary="Accidental shape broadcasting creates unintended 2D tensors.",
            mastery="solid",
            confidence=5,
            last_reviewed=date(2026, 12, 1),
            next_review=date(2026, 12, 31),
        ),
    ]
    for concept in concepts:
        _write_concept(repo, concept)

    return repo


def test_scheduler_intervals_deterministic() -> None:
    d0 = date(2026, 12, 9)
    assert compute_next_interval_days("fail") == 1
    assert compute_next_interval_days("partial") == 3

    # Pass progression: 3 -> 7 -> 14 -> 30 -> 60 -> 60
    assert compute_next_interval_days("pass") == 3
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 12, 1), next_review=date(2026, 12, 2)
        )
        == 3
    )
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 12, 1), next_review=date(2026, 12, 4)
        )
        == 7
    )
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 12, 1), next_review=date(2026, 12, 8)
        )
        == 14
    )
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 12, 1), next_review=date(2026, 12, 15)
        )
        == 30
    )
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 12, 1), next_review=date(2026, 12, 31)
        )
        == 60
    )
    assert (
        compute_next_interval_days(
            "pass", last_reviewed=date(2026, 10, 1), next_review=date(2026, 11, 30)
        )
        == 60
    )

    assert compute_next_review_date("fail", review_date=d0) == date(2026, 12, 10)
    assert compute_next_review_date("partial", review_date=d0) == date(2026, 12, 12)
    assert compute_next_review_date("pass", review_date=d0) == date(2026, 12, 12)


def test_sync_index_generates_and_is_idempotent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _create_repo(tmp_path)

    exit_code_1 = cli_main(["sync-index", "--root", str(repo)])
    assert exit_code_1 == 0
    out_1 = capsys.readouterr().out
    assert "wiki/index.md" in out_1

    index_path = repo / "wiki" / "index.md"
    first_content = index_path.read_text(encoding="utf-8")
    assert "## Concepts" in first_content
    assert "## Patterns" in first_content
    assert "## Pitfalls" in first_content
    assert "[Autograd](concepts/autograd.md)" in first_content
    assert "[Gradient Clipping](patterns/gradient-clipping.md)" in first_content
    assert "[Silent Broadcasting Bug](pitfalls/silent-broadcasting.md)" in first_content
    assert "Total: 4" in first_content

    exit_code_2 = cli_main(["sync-index", "--root", str(repo)])
    assert exit_code_2 == 0
    _ = capsys.readouterr()
    assert index_path.read_text(encoding="utf-8") == first_content


def test_review_due_sorting_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _create_repo(tmp_path)

    exit_code = cli_main(["review-due", "--root", str(repo), "--date", "2026-12-09", "--json"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["as_of"] == "2026-12-09"
    assert payload["count"] == 3
    ids = [item["id"] for item in payload["due"]]
    # backpropagation & autograd are both 5d overdue; backpropagation has lower mastery
    # gradient-clipping is 0 days overdue; silent-broadcasting is not due (2026-12-31)
    assert ids == ["backpropagation", "autograd", "gradient-clipping"]
    assert payload["due"][0]["overdue_days"] == 5
    assert payload["due"][2]["overdue_days"] == 0

    # Text mode
    exit_code_text = cli_main(["review-due", "--root", str(repo), "--date", "2026-12-09"])
    assert exit_code_text == 0
    text_out = capsys.readouterr().out
    assert "backpropagation" in text_out
    assert "autograd" in text_out
    assert "silent-broadcasting" not in text_out


def test_review_due_tiebreak_by_misconceptions_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _create_repo(tmp_path)
    # Add another exposed concept with the same due date (2026-12-04) but 3 misconceptions
    _write_concept(
        repo,
        _make_concept(
            "cross-entropy",
            title="Cross Entropy",
            mastery="exposed",
            confidence=2,
            last_reviewed=date(2026, 12, 1),
            next_review=date(2026, 12, 4),
            misconceptions=["m1", "m2", "m3"],
        ),
    )

    exit_code = cli_main(["review-due", "--root", str(repo), "--date", "2026-12-09", "--json"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    ids = [item["id"] for item in payload["due"]]
    # cross-entropy (5d overdue, exposed, 3 misconceptions) beats backpropagation (2 misconceptions)
    assert ids[:2] == ["cross-entropy", "backpropagation"]


def test_status_dashboard_concise_and_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _create_repo(tmp_path)

    exit_code = cli_main(["status", "--root", str(repo), "--date", "2026-12-09"])
    assert exit_code == 0
    text_out = capsys.readouterr().out
    lines = text_out.splitlines()
    assert len(lines) <= 40
    assert "LLM Core & Research Engineer" in text_out
    assert "p1-m1-autograd" in text_out
    assert "Implement Value.backward" in text_out
    assert "backpropagation" in text_out
    assert "Confused local grad accumulation" in text_out

    exit_code_json = cli_main(["status", "--root", str(repo), "--date", "2026-12-09", "--json"])
    assert exit_code_json == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["north_star"] == "LLM Core & Research Engineer"
    assert payload["active_phase"]["id"] == "phase-1-foundations"
    assert payload["active_module"]["id"] == "p1-m1-autograd"
    assert payload["mastery_distribution"]["total"] == 4
    assert payload["mastery_distribution"]["counts"]["implemented"] == 1
    assert len(payload["top_due_reviews"]) == 3
    assert len(payload["active_misconceptions"]) == 3


def test_new_concept_creates_valid_note_syncs_index_and_passes_validate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _create_repo(tmp_path)
    assert cli_main(["sync-index", "--root", str(repo)]) == 0
    _ = capsys.readouterr()

    exit_code = cli_main(
        [
            "new-concept",
            "cross-entropy-loss",
            "--root",
            str(repo),
            "--title",
            "Cross-Entropy Loss",
            "--category",
            "concepts",
            "--summary",
            "Negative log-likelihood of the target class under predicted probabilities.",
            "--prerequisite",
            "backpropagation",
            "--mastery",
            "unseen",
            "--confidence",
            "1",
        ]
    )
    assert exit_code == 0
    _ = capsys.readouterr()

    concept_path = repo / "wiki" / "concepts" / "cross-entropy-loss.md"
    assert concept_path.exists()
    fm, body = parse_markdown_frontmatter(
        concept_path.read_text(encoding="utf-8"), ConceptFrontmatter
    )
    assert fm.id == "cross-entropy-loss"
    assert fm.prerequisites == ["backpropagation"]
    assert "# Cross-Entropy Loss" in body

    # wiki/index.md was auto-synced
    index_text = (repo / "wiki" / "index.md").read_text(encoding="utf-8")
    assert "[Cross-Entropy Loss](concepts/cross-entropy-loss.md)" in index_text

    # Full validate passes
    report = validate_repo(repo)
    assert report.ok, report.issues

    # Duplicate creation fails cleanly
    dup_code = cli_main(["new-concept", "cross-entropy-loss", "--root", str(repo)])
    assert dup_code == 1
    _ = capsys.readouterr()


def test_record_review_updates_frontmatter_preserves_body_and_syncs_index(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _create_repo(tmp_path)
    custom_body = "\n# Autograd\n\nCustom user body with equations: $dy/dx$.\nKeep verbatim!\n"
    concept_path = repo / "wiki" / "concepts" / "autograd.md"
    orig_fm, _ = parse_markdown_frontmatter(
        concept_path.read_text(encoding="utf-8"), ConceptFrontmatter
    )
    concept_path.write_text(dump_markdown_frontmatter(orig_fm, custom_body), encoding="utf-8")

    # Pass review (previous interval was 3d: Dec 1 -> Dec 4, so next should be +7d -> Dec 16)
    exit_code = cli_main(
        [
            "record-review",
            "autograd",
            "--root",
            str(repo),
            "--outcome",
            "pass",
            "--date",
            "2026-12-09",
            "--confidence",
            "4",
            "--clear-misconception",
            "Confused local grad accumulation on fan-out nodes",
            "--add-misconception",
            "Watch out for in-place tensor ops",
        ]
    )
    assert exit_code == 0
    _ = capsys.readouterr()

    updated_fm, updated_body = parse_markdown_frontmatter(
        concept_path.read_text(encoding="utf-8"), ConceptFrontmatter
    )
    assert updated_body == custom_body
    assert updated_fm.last_reviewed == date(2026, 12, 9)
    assert updated_fm.next_review == date(2026, 12, 16)
    assert updated_fm.mastery == "explained"
    assert updated_fm.confidence == 4
    assert updated_fm.misconceptions == ["Watch out for in-place tensor ops"]

    # wiki/index.md reflects updated mastery and next_review
    index_text = (repo / "wiki" / "index.md").read_text(encoding="utf-8")
    assert "`explained` | `2026-12-16`" in index_text

    # Fail review resets interval to +1d and preserves body
    fail_code = cli_main(
        [
            "record-review",
            "autograd",
            "--root",
            str(repo),
            "--outcome",
            "fail",
            "--date",
            "2026-12-16",
            "--mastery",
            "implemented",
            "--json",
        ]
    )
    assert fail_code == 0
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["next_review"] == "2026-12-17"
    assert fail_payload["interval_days"] == 1
    assert fail_payload["mastery"] == "implemented"

    final_fm, final_body = parse_markdown_frontmatter(
        concept_path.read_text(encoding="utf-8"), ConceptFrontmatter
    )
    assert final_body == custom_body
    assert final_fm.next_review == date(2026, 12, 17)

    # Full validate still passes
    report = validate_repo(repo)
    assert report.ok, report.issues


def test_makefile_has_validate_sync_index_status_targets() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    makefile_text = (repo_root / "Makefile").read_text(encoding="utf-8")
    assert "validate:" in makefile_text
    assert "sync-index:" in makefile_text
    assert "status:" in makefile_text
