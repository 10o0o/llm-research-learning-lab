"""Repository-level integrity tests against the real Learning OS workspace."""

from __future__ import annotations

from pathlib import Path

from learning_os.parser import count_file_lines
from learning_os.validator import validate_repo

REPO_ROOT = Path(__file__).resolve().parents[1]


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
