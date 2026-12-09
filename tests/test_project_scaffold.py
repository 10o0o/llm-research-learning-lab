"""Tests for US-001 project scaffold, gitignore rules, and secret hygiene."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_GITIGNORE_ENTRIES = [
    "/private",
    "/materials/private",
    "/practice/private",
    "/runtime",
    ".venv",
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
]

FORBIDDEN_SECRET_PREFIXES = ("sk-", "ghp_", "github_pat_", "AKIA", "hf_", "wandb_")


def test_learn_cli_help_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "learning_os.cli", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "learn" in result.stdout


def test_gitignore_public_safe_and_root_anchored() -> None:
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    lines = {line.strip() for line in gitignore.splitlines() if line.strip()}
    for entry in REQUIRED_GITIGNORE_ENTRIES:
        assert entry in lines, f"Missing required .gitignore entry: {entry}"


def test_env_example_is_secret_only_and_empty() -> None:
    env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    non_comment_lines = [
        line.strip()
        for line in env_example.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert non_comment_lines, ".env.example must define at least one canonical secret key"

    for line in non_comment_lines:
        assert re.fullmatch(r"[A-Z][A-Z0-9_]*=", line), (
            f".env.example line must be an empty canonical KEY= placeholder: {line!r}"
        )
        key = line[:-1]
        assert any(token in key for token in ("KEY", "TOKEN", "SECRET")), (
            f".env.example should contain secret keys only, found: {key!r}"
        )
        for prefix in FORBIDDEN_SECRET_PREFIXES:
            assert prefix not in line


def test_agents_md_lean_and_claude_symlink_valid() -> None:
    agents_path = REPO_ROOT / "AGENTS.md"
    agents_text = agents_path.read_text(encoding="utf-8")
    assert len(agents_text.splitlines()) <= 80
    assert "- Fast Check: `make check`" in agents_text

    claude_path = REPO_ROOT / "CLAUDE.md"
    assert claude_path.is_symlink()
    assert claude_path.resolve() == agents_path.resolve()


def test_legacy_hub_docs_removed_and_policy_retained() -> None:
    removed_paths = [
        "ROADMAP.md",
        "CURRICULUM.md",
        "STATE.md",
        "docs/external-practice.md",
        "docs/plans/project-based-learning.md",
        "docs/plans/project-based-learning-implementation.md",
        ".agents/skills/study-session",
        "scripts/check_links.py",
        "scripts/test_check_links.py",
    ]
    for rel_path in removed_paths:
        assert not (REPO_ROOT / rel_path).exists(), f"Legacy path still exists: {rel_path}"

    assert (REPO_ROOT / ".agents/references/official-course-policies.md").is_file()
