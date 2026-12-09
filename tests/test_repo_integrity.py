"""Repository-level integrity tests against the real Learning OS workspace."""

from __future__ import annotations

from pathlib import Path

import yaml

from learning_os.parser import count_file_lines
from learning_os.validator import validate_repo

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SKILLS = ("study-start", "study-wrap", "curriculum-adapt", "wiki-lint")


def test_repo_passes_validator() -> None:
    report = validate_repo(REPO_ROOT)
    details = "\n".join(
        f"[{issue.severity.upper()}] {issue.code} ({issue.path}): {issue.message}"
        for issue in report.issues
    )
    assert report.ok, f"Repository validation failed:\n{details}"
    assert report.error_count == 0


def test_state_yaml_within_bootstrap_line_budget() -> None:
    state_path = REPO_ROOT / "state.yaml"
    assert state_path.is_file()
    assert count_file_lines(state_path) <= 40


def test_agents_md_budget_and_check_commands() -> None:
    agents_path = REPO_ROOT / "AGENTS.md"
    assert agents_path.is_file()
    assert count_file_lines(agents_path) <= 80
    content = agents_path.read_text(encoding="utf-8")
    assert "- Fast Check: `make check`" in content
    assert "- Full Check: `make check`" in content


def test_agent_harness_symlinks_resolve() -> None:
    claude_md = REPO_ROOT / "CLAUDE.md"
    assert claude_md.is_symlink()
    assert claude_md.resolve() == (REPO_ROOT / "AGENTS.md").resolve()

    claude_skills = REPO_ROOT / ".claude" / "skills"
    assert claude_skills.is_symlink()
    assert claude_skills.resolve() == (REPO_ROOT / ".agents" / "skills").resolve()


def test_on_demand_skills_have_valid_frontmatter() -> None:
    skills_dir = REPO_ROOT / ".agents" / "skills"
    for skill_name in REQUIRED_SKILLS:
        skill_file = skills_dir / skill_name / "SKILL.md"
        assert skill_file.is_file(), f"Missing skill file: {skill_file}"
        raw = skill_file.read_text(encoding="utf-8")
        assert raw.startswith("---\n"), f"{skill_file} must start with YAML frontmatter"
        parts = raw.split("\n---\n", 1)
        assert len(parts) == 2, f"{skill_file} missing closing frontmatter delimiter"
        meta = yaml.safe_load(parts[0][4:])
        assert isinstance(meta, dict), f"{skill_file} frontmatter must be a mapping"
        assert meta.get("name") == skill_name
        description = meta.get("description")
        assert isinstance(description, str) and len(description.strip()) >= 10
