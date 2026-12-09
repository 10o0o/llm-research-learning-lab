"""Tests for US-003 deterministic validator engine and wiki index renderer."""

from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

from learning_os.cli import main as cli_main
from learning_os.models import ConceptFrontmatter
from learning_os.parser import dump_markdown_frontmatter
from learning_os.validator import validate_repo
from learning_os.wiki import render_wiki_index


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
    lab_refs: list[str] | None = None,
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
            "last_reviewed": None,
            "next_review": None,
            "misconceptions": [],
            "lab_refs": lab_refs or [],
            "sources": [],
        }
    )


def _write_concept(
    repo: Path,
    concept: ConceptFrontmatter,
    body: str = "\n## 핵심 직관\n\n설명입니다.\n\n## Core Mechanics\n\nDetails.\n",
) -> Path:
    path = repo / "wiki" / concept.category / f"{concept.id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_markdown_frontmatter(concept, body), encoding="utf-8")
    return path


def _create_valid_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    (repo / ".gitignore").write_text(
        "\n".join(
            [
                "/private",
                ".env",
                ".env.*",
                "!.env.example",
                "*.pt",
                "*.pth",
                "*.safetensors",
                "*.bin",
                "*.gguf",
                "*.ckpt",
                "*.onnx",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (repo / ".env.example").write_text("OPENAI_API_KEY=\n", encoding="utf-8")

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
                "        definition_of_done: Implement Value and pass gradcheck",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (repo / "labs" / "01-foundations").mkdir(parents=True, exist_ok=True)
    (repo / "labs" / "01-foundations" / "README.md").write_text(
        "# Foundations Lab\n\nSee [Autograd](../../wiki/concepts/autograd.md#핵심-직관).\n",
        encoding="utf-8",
    )

    c1 = _make_concept("autograd", lab_refs=["labs/01-foundations/README.md"])
    c2 = _make_concept("backpropagation", prerequisites=["autograd"])
    _write_concept(repo, c1)
    _write_concept(
        repo,
        c2,
        body=(
            "\n## 핵심 직관\n\n"
            "Depends on [Autograd](autograd.md#core-mechanics).\n\n"
            "```markdown\n[[not-a-real-wikilink]]\n[fake](missing.md)\n```\n\n"
            "Inline code `[[also-ignored]]` and `[also](missing.md)` are fine.\n"
        ),
    )
    (repo / "wiki" / "index.md").write_text(render_wiki_index([c1, c2]), encoding="utf-8")

    (repo / "state.yaml").write_text(
        "\n".join(
            [
                "updated_at: 2026-12-09",
                "active_phase: phase-1-foundations",
                "active_module: p1-m1-autograd",
                "active_lab: labs/01-foundations",
                "next_action: Implement Value.__add__ and backward()",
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

    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial valid repo")
    return repo


def test_render_wiki_index_is_deterministic_and_grouped() -> None:
    c_pitfall = _make_concept("zero-grad-bug", category="pitfalls", mastery="exposed")
    c_pattern = _make_concept("residual-stream", category="patterns", mastery="implemented")
    c_concept_b = _make_concept("backprop", category="concepts", mastery="solid")
    c_concept_a = ConceptFrontmatter.model_validate(
        {
            "id": "autograd",
            "title": "Autograd | Reverse-Mode",
            "category": "concepts",
            "summary": "Reverse-mode AD | chain rule",
            "prerequisites": [],
            "mastery": "explained",
            "confidence": 4,
            "last_reviewed": date(2026, 12, 1),
            "next_review": date(2026, 12, 8),
            "misconceptions": [],
            "lab_refs": [],
            "sources": [],
        }
    )

    rendered_1 = render_wiki_index([c_pitfall, c_concept_b, c_pattern, c_concept_a])
    rendered_2 = render_wiki_index([c_concept_a, c_pattern, c_concept_b, c_pitfall])
    assert rendered_1 == rendered_2
    assert "[Autograd \\| Reverse-Mode](concepts/autograd.md)" in rendered_1
    assert "2026-12-08" in rendered_1
    assert rendered_1.index("## Concepts") < rendered_1.index("## Patterns")
    assert rendered_1.index("## Patterns") < rendered_1.index("## Pitfalls")
    assert rendered_1.index("concepts/autograd.md") < rendered_1.index("concepts/backprop.md")


def test_validate_repo_passes_on_valid_repo(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    report = validate_repo(repo)
    assert report.ok, f"Unexpected validation issues: {report.issues}"
    assert report.error_count == 0


def test_validate_repo_catches_missing_core_files_and_schema_errors(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    (repo / "profile.yaml").unlink()
    (repo / "curriculum" / "plan.yaml").write_text("track_name: bad\nextra: 1\n", encoding="utf-8")

    report = validate_repo(repo)
    codes = {issue.code for issue in report.issues}
    assert not report.ok
    assert "MISSING_REQUIRED_FILE" in codes
    assert "SCHEMA_ERROR" in codes


def test_validate_repo_enforces_state_60_line_hard_cap(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    state_path = repo / "state.yaml"
    base_text = state_path.read_text(encoding="utf-8")

    # Exactly 60 lines -> valid
    base_lines = base_text.splitlines()
    padded_60 = base_lines + ["# pad"] * (60 - len(base_lines))
    state_path.write_text("\n".join(padded_60) + "\n", encoding="utf-8")
    assert validate_repo(repo).ok

    # 61 lines -> fails
    padded_61 = padded_60 + ["# overflow"]
    state_path.write_text("\n".join(padded_61) + "\n", encoding="utf-8")
    report = validate_repo(repo)
    assert not report.ok
    assert any(issue.code == "STATE_LINE_LIMIT_EXCEEDED" for issue in report.issues)


def test_validate_repo_catches_wiki_naming_duplicate_and_lab_ref_errors(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)

    # Filename stem mismatch
    bad_name = _make_concept("softmax")
    mismatch_path = repo / "wiki" / "concepts" / "wrong-name.md"
    mismatch_path.write_text(dump_markdown_frontmatter(bad_name, "\n# Softmax\n"), encoding="utf-8")

    # Category mismatch (pitfalls concept stored under patterns/)
    cat_mismatch = _make_concept("cat-mismatch", category="pitfalls")
    cat_path = repo / "wiki" / "patterns" / "cat-mismatch.md"
    cat_path.parent.mkdir(parents=True, exist_ok=True)
    cat_path.write_text(dump_markdown_frontmatter(cat_mismatch, "\n# Mismatch\n"), encoding="utf-8")

    # Invalid frontmatter (missing --- delimiter)
    (repo / "wiki" / "concepts" / "broken-frontmatter.md").write_text(
        "# No frontmatter\n", encoding="utf-8"
    )

    # Duplicate ID in another category + missing lab_ref
    dup = _make_concept(
        "autograd",
        category="pitfalls",
        lab_refs=["labs/does-not-exist.py", "../../outside.py"],
    )
    _write_concept(repo, dup)

    report = validate_repo(repo)
    codes = {issue.code for issue in report.issues}
    assert "WIKI_ID_FILENAME_MISMATCH" in codes
    assert "WIKI_CATEGORY_MISMATCH" in codes
    assert "FRONTMATTER_PARSE_ERROR" in codes
    assert "DUPLICATE_CONCEPT_ID" in codes
    assert "MISSING_LAB_REF" in codes
    assert "LAB_REF_ESCAPES_ROOT" in codes


def test_validate_repo_catches_missing_prereq_cycles_and_allows_diamond_dag(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)

    # Diamond DAG: d <- b, d <- c, b <- a, c <- a (acyclic -> valid)
    c_a = _make_concept("node-a")
    c_b = _make_concept("node-b", prerequisites=["node-a"])
    c_c = _make_concept("node-c", prerequisites=["node-a"])
    c_d = _make_concept("node-d", prerequisites=["node-b", "node-c"])
    for concept in (c_a, c_b, c_c, c_d):
        _write_concept(repo, concept)

    # Re-sync index including existing concepts
    existing = [
        _make_concept("autograd", lab_refs=["labs/01-foundations/README.md"]),
        _make_concept("backpropagation", prerequisites=["autograd"]),
        c_a,
        c_b,
        c_c,
        c_d,
    ]
    (repo / "wiki" / "index.md").write_text(render_wiki_index(existing), encoding="utf-8")
    assert validate_repo(repo).ok

    # Introduce 3-node cycle + self-cycle + missing prereq
    cyc_1 = _make_concept("cyc-1", prerequisites=["cyc-2"])
    cyc_2 = _make_concept("cyc-2", prerequisites=["cyc-3"])
    cyc_3 = _make_concept("cyc-3", prerequisites=["cyc-1"])
    self_cyc = _make_concept("self-loop", prerequisites=["self-loop", "ghost-concept"])
    for concept in (cyc_1, cyc_2, cyc_3, self_cyc):
        _write_concept(repo, concept)
    (repo / "wiki" / "index.md").write_text(
        render_wiki_index(existing + [cyc_1, cyc_2, cyc_3, self_cyc]),
        encoding="utf-8",
    )

    report = validate_repo(repo)
    codes = [issue.code for issue in report.issues]
    assert "MISSING_PREREQUISITE" in codes
    assert codes.count("PREREQUISITE_CYCLE") >= 2


def test_validate_repo_catches_state_cross_reference_errors(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    (repo / "state.yaml").write_text(
        "\n".join(
            [
                "updated_at: 2026-12-09",
                "active_phase: nonexistent-phase",
                "active_module: nonexistent-module",
                "active_lab: labs/01-foundations",
                "next_action: Fix cross-refs",
                "blocked_on: []",
                "recent_focus: []",
                "pending_reviews:",
                "  - nonexistent-concept",
                "",
            ]
        ),
        encoding="utf-8",
    )

    report = validate_repo(repo)
    codes = {issue.code for issue in report.issues}
    assert "INVALID_ACTIVE_PHASE" in codes
    assert "INVALID_ACTIVE_MODULE" in codes
    assert "MISSING_PENDING_REVIEW" in codes


def test_validate_repo_catches_wiki_index_drift(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    (repo / "wiki" / "index.md").write_text("# Stale Index\n", encoding="utf-8")

    report = validate_repo(repo)
    assert not report.ok
    assert any(issue.code == "INDEX_OUT_OF_SYNC" for issue in report.issues)


def test_validate_repo_catches_broken_links_anchors_escape_and_wikilinks(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)
    (repo / "README.md").write_text(
        "\n".join(
            [
                "# Repo",
                "",
                "- Broken file: [Missing](docs/nope.md)",
                "- Escaping root: [Escape](../../../etc/passwd)",
                "- Broken anchor: [Bad Anchor](wiki/concepts/autograd.md#missing-section)",
                "- Valid Korean anchor: [Good](wiki/concepts/autograd.md#핵심-직관)",
                "- Forbidden wikilink: [[autograd]]",
                "",
            ]
        ),
        encoding="utf-8",
    )

    report = validate_repo(repo)
    codes = {issue.code for issue in report.issues}
    assert "BROKEN_LINK" in codes
    assert "LINK_ESCAPES_ROOT" in codes
    assert "BROKEN_ANCHOR" in codes
    assert "FORBIDDEN_WIKILINK" in codes


def test_validate_repo_public_safety_catches_secrets_env_weights_and_large_files(
    tmp_path: Path,
) -> None:
    repo = _create_valid_repo(tmp_path)

    # Secret patterns (constructed via concatenation so this test file itself stays clean)
    secrets_doc = "\n".join(
        [
            "openai = " + "sk-" + "a1b2c3d4e5f6g7h8i9j0k1l2",
            "gh = " + "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4",
            "gh_pat = " + "github_pat_" + "11AAAAAA0123456789_abcdef0123",
            "aws = " + "AKIA" + "IOSFODNN7EXAMPLE",
            "-----BEGIN " + "RSA PRIVATE KEY-----",
        ]
    )
    (repo / "notes.txt").write_text(secrets_doc + "\n", encoding="utf-8")

    # Force-tracked .env and weight file
    (repo / ".env").write_text("LOCAL_SECRET=1\n", encoding="utf-8")
    (repo / "model.safetensors").write_bytes(b"weights")
    _git(repo, "add", "-f", ".env", "model.safetensors")

    # Large non-ignored file (> 5 MB)
    (repo / "huge.txt").write_bytes(b"x" * (5 * 1024 * 1024 + 1))

    report = validate_repo(repo)
    codes = {issue.code for issue in report.issues}
    secret_issues = [issue for issue in report.issues if issue.code == "FORBIDDEN_SECRET"]
    assert len(secret_issues) == 5
    assert "FORBIDDEN_ENV_FILE" in codes
    assert "FORBIDDEN_WEIGHT_FILE" in codes
    assert "FILE_TOO_LARGE" in codes


def test_validate_repo_ignores_gitignored_private_files_and_weights(tmp_path: Path) -> None:
    repo = _create_valid_repo(tmp_path)

    # Gitignored private dir with broken links, wikilinks, and secret tokens
    private_dir = repo / "private"
    private_dir.mkdir()
    (private_dir / "scratch.md").write_text(
        "# Private\n[Broken](nope.md) [[wikilink]] " + "sk-" + "1234567890abcdefghijklmno\n",
        encoding="utf-8",
    )

    # Gitignored local .env and large weight checkpoint
    (repo / ".env").write_text("OPENAI_API_KEY=" + "sk-" + "1234567890abcdefghijklmno\n")
    (repo / "labs" / "checkpoint.pt").write_bytes(b"0" * (5 * 1024 * 1024 + 10))

    report = validate_repo(repo)
    assert report.ok, f"Gitignored files caused false positives: {report.issues}"


def test_cli_validate_exit_codes_and_json_output(tmp_path: Path, capsys: object) -> None:
    import pytest

    assert isinstance(capsys, pytest.CaptureFixture)
    repo = _create_valid_repo(tmp_path)

    rc_ok = cli_main(["validate", "--root", str(repo), "--json"])
    assert rc_ok == 0
    payload_ok = json.loads(capsys.readouterr().out)
    assert payload_ok["ok"] is True
    assert payload_ok["error_count"] == 0
    assert payload_ok["issues"] == []

    # Break wiki/index.md and verify exit code 1 + JSON issue report
    (repo / "wiki" / "index.md").write_text("# Drifted\n", encoding="utf-8")
    rc_fail = cli_main(["validate", "--root", str(repo), "--json"])
    assert rc_fail == 1
    payload_fail = json.loads(capsys.readouterr().out)
    assert payload_fail["ok"] is False
    assert payload_fail["error_count"] >= 1
    assert any(item["code"] == "INDEX_OUT_OF_SYNC" for item in payload_fail["issues"])

    # Text mode returns 1 on error and mentions the code
    rc_text_fail = cli_main(["validate", "--root", str(repo)])
    assert rc_text_fail == 1
    text_out = capsys.readouterr().out
    assert "INDEX_OUT_OF_SYNC" in text_out
