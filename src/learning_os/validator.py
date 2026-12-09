"""Deterministic repository validator for the Personal LLM Learning OS."""

from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

from pydantic import ValidationError

from learning_os.models import (
    ConceptFrontmatter,
    CurriculumPlan,
    LearnerProfile,
    LearningState,
    StrictModel,
)
from learning_os.parser import (
    ParseError,
    count_file_lines,
    load_yaml_file,
    parse_markdown_frontmatter,
)
from learning_os.wiki import WIKI_CATEGORIES, render_wiki_index

Severity = Literal["error", "warning"]

STATE_MAX_LINES = 60
MAX_PUBLIC_FILE_BYTES = 5 * 1024 * 1024

FORBIDDEN_WEIGHT_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".pth", ".safetensors", ".bin", ".gguf", ".ckpt", ".onnx"}
)

_FALLBACK_IGNORED_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OpenAI/Anthropic key (sk-)", re.compile(r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}")),
    ("GitHub token (ghp_)", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token (github_pat_)", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS Access Key (AKIA)", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key PEM block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
)

_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")
_WIKILINK_RE = re.compile(r"\[\[[^\]\n]+\]\]")
_INLINE_LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(([^)\n]+)\)")
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_HTML_ANCHOR_RE = re.compile(r"""<a\s+[^>]*(?:id|name)=["']([^"']+)["']""", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MD_LINK_IN_HEADING_RE = re.compile(r"!?\[([^\]]*)\]\([^)]+\)")


class ValidationIssue(StrictModel):
    """A single structured issue reported by validate_repo."""

    severity: Severity
    code: str
    path: str
    message: str


class ValidationReport(StrictModel):
    """Structured result returned by validate_repo."""

    ok: bool
    error_count: int
    warning_count: int
    issues: list[ValidationIssue]


def _add_error(issues: list[ValidationIssue], code: str, path: str, message: str) -> None:
    issues.append(ValidationIssue(severity="error", code=code, path=path, message=message))


def _discover_candidate_files(root: Path) -> list[str]:
    """Return sorted repo-relative POSIX paths of tracked and non-ignored files."""
    git_check = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if git_check.returncode == 0:
        ls_result = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            check=False,
        )
        if ls_result.returncode == 0:
            raw_entries = ls_result.stdout.decode("utf-8", errors="surrogateescape").split("\0")
            unique_paths = sorted(
                {entry for entry in raw_entries if entry and (root / entry).is_file()}
            )
            return unique_paths

    # Fallback when root is not a Git repository.
    discovered: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in _FALLBACK_IGNORED_DIRS for part in rel_parts):
            continue
        discovered.append(path.relative_to(root).as_posix())
    return sorted(discovered)


def _check_core_yaml(
    root: Path,
    issues: list[ValidationIssue],
) -> tuple[LearnerProfile | None, LearningState | None, CurriculumPlan | None]:
    profile: LearnerProfile | None = None
    state: LearningState | None = None
    plan: CurriculumPlan | None = None

    profile_path = root / "profile.yaml"
    if not profile_path.is_file():
        _add_error(issues, "MISSING_REQUIRED_FILE", "profile.yaml", "Missing required profile.yaml")
    else:
        try:
            profile = load_yaml_file(profile_path, LearnerProfile)
        except (ParseError, OSError) as exc:
            _add_error(issues, "YAML_PARSE_ERROR", "profile.yaml", str(exc))
        except ValidationError as exc:
            _add_error(issues, "SCHEMA_ERROR", "profile.yaml", f"Invalid LearnerProfile: {exc}")

    state_path = root / "state.yaml"
    if not state_path.is_file():
        _add_error(issues, "MISSING_REQUIRED_FILE", "state.yaml", "Missing required state.yaml")
    else:
        try:
            line_count = count_file_lines(state_path)
        except OSError as exc:
            _add_error(issues, "YAML_PARSE_ERROR", "state.yaml", str(exc))
        else:
            if line_count > STATE_MAX_LINES:
                _add_error(
                    issues,
                    "STATE_LINE_LIMIT_EXCEEDED",
                    "state.yaml",
                    f"state.yaml has {line_count} lines (hard cap: {STATE_MAX_LINES})",
                )
        try:
            state = load_yaml_file(state_path, LearningState)
        except (ParseError, OSError) as exc:
            _add_error(issues, "YAML_PARSE_ERROR", "state.yaml", str(exc))
        except ValidationError as exc:
            _add_error(issues, "SCHEMA_ERROR", "state.yaml", f"Invalid LearningState: {exc}")

    plan_path = root / "curriculum" / "plan.yaml"
    if not plan_path.is_file():
        _add_error(
            issues,
            "MISSING_REQUIRED_FILE",
            "curriculum/plan.yaml",
            "Missing required curriculum/plan.yaml",
        )
    else:
        try:
            plan = load_yaml_file(plan_path, CurriculumPlan)
        except (ParseError, OSError) as exc:
            _add_error(issues, "YAML_PARSE_ERROR", "curriculum/plan.yaml", str(exc))
        except ValidationError as exc:
            _add_error(
                issues,
                "SCHEMA_ERROR",
                "curriculum/plan.yaml",
                f"Invalid CurriculumPlan: {exc}",
            )

    return profile, state, plan


def _check_wiki_files(
    root: Path,
    root_resolved: Path,
    candidate_files: list[str],
    issues: list[ValidationIssue],
) -> tuple[dict[str, ConceptFrontmatter], dict[str, str], list[ConceptFrontmatter]]:
    concepts_by_id: dict[str, ConceptFrontmatter] = {}
    concept_paths: dict[str, str] = {}
    valid_concepts: list[ConceptFrontmatter] = []

    category_set = set(WIKI_CATEGORIES)
    wiki_rel_files = [
        rel
        for rel in candidate_files
        if rel.startswith("wiki/")
        and rel.endswith(".md")
        and len(Path(rel).parts) == 3
        and Path(rel).parts[1] in category_set
    ]

    for rel in wiki_rel_files:
        md_path = root / rel
        folder_category = Path(rel).parts[1]
        try:
            text = md_path.read_text(encoding="utf-8")
            frontmatter, _ = parse_markdown_frontmatter(text, ConceptFrontmatter)
        except (ParseError, OSError) as exc:
            _add_error(issues, "FRONTMATTER_PARSE_ERROR", rel, str(exc))
            continue
        except ValidationError as exc:
            _add_error(issues, "SCHEMA_ERROR", rel, f"Invalid ConceptFrontmatter: {exc}")
            continue

        if md_path.stem != frontmatter.id:
            _add_error(
                issues,
                "WIKI_ID_FILENAME_MISMATCH",
                rel,
                f"Filename stem '{md_path.stem}' does not match frontmatter id '{frontmatter.id}'",
            )

        if frontmatter.category != folder_category:
            _add_error(
                issues,
                "WIKI_CATEGORY_MISMATCH",
                rel,
                (
                    f"Frontmatter category '{frontmatter.category}' does not match "
                    f"folder '{folder_category}'"
                ),
            )

        for lab_ref in frontmatter.lab_refs:
            resolved_ref = (root / lab_ref).resolve()
            if not resolved_ref.is_relative_to(root_resolved):
                _add_error(
                    issues,
                    "LAB_REF_ESCAPES_ROOT",
                    rel,
                    f"lab_ref '{lab_ref}' escapes repository root",
                )
            elif not resolved_ref.exists():
                _add_error(
                    issues,
                    "MISSING_LAB_REF",
                    rel,
                    f"lab_ref '{lab_ref}' does not exist",
                )

        if frontmatter.id in concepts_by_id:
            existing_path = concept_paths[frontmatter.id]
            _add_error(
                issues,
                "DUPLICATE_CONCEPT_ID",
                rel,
                f"Duplicate concept id '{frontmatter.id}' (already defined in {existing_path})",
            )
            continue

        concepts_by_id[frontmatter.id] = frontmatter
        concept_paths[frontmatter.id] = rel
        valid_concepts.append(frontmatter)

    return concepts_by_id, concept_paths, valid_concepts


def _check_cross_refs_and_dag(
    concepts_by_id: dict[str, ConceptFrontmatter],
    concept_paths: dict[str, str],
    state: LearningState | None,
    plan: CurriculumPlan | None,
    issues: list[ValidationIssue],
) -> None:
    # 1. Prerequisite existence
    for concept_id in sorted(concepts_by_id):
        concept = concepts_by_id[concept_id]
        rel = concept_paths[concept_id]
        for prereq_id in concept.prerequisites:
            if prereq_id not in concepts_by_id:
                _add_error(
                    issues,
                    "MISSING_PREREQUISITE",
                    rel,
                    f"Prerequisite '{prereq_id}' does not exist in wiki/",
                )

    # 2. Prerequisite DAG cycle detection (3-color DFS)
    visit_state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited
    stack: list[str] = []
    reported_cycles: set[frozenset[str]] = set()

    def _dfs(node: str) -> None:
        visit_state[node] = 1
        stack.append(node)
        for prereq in concepts_by_id[node].prerequisites:
            if prereq not in concepts_by_id:
                continue
            prereq_state = visit_state.get(prereq, 0)
            if prereq_state == 1:
                cycle_start = stack.index(prereq)
                cycle_nodes = stack[cycle_start:] + [prereq]
                cycle_key = frozenset(cycle_nodes)
                if cycle_key not in reported_cycles:
                    reported_cycles.add(cycle_key)
                    _add_error(
                        issues,
                        "PREREQUISITE_CYCLE",
                        concept_paths[node],
                        f"Prerequisite cycle detected: {' -> '.join(cycle_nodes)}",
                    )
            elif prereq_state == 0:
                _dfs(prereq)
        stack.pop()
        visit_state[node] = 2

    for concept_id in sorted(concepts_by_id):
        if visit_state.get(concept_id, 0) == 0:
            _dfs(concept_id)

    # 3. State -> Curriculum cross-references
    if state is not None and plan is not None:
        phases_by_id = {phase.id: phase for phase in plan.phases}
        modules_to_phase = {
            module.id: phase.id for phase in plan.phases for module in phase.modules
        }

        if state.active_phase not in phases_by_id:
            _add_error(
                issues,
                "INVALID_ACTIVE_PHASE",
                "state.yaml",
                f"active_phase '{state.active_phase}' not found in curriculum/plan.yaml",
            )

        if state.active_module not in modules_to_phase:
            _add_error(
                issues,
                "INVALID_ACTIVE_MODULE",
                "state.yaml",
                f"active_module '{state.active_module}' not found in curriculum/plan.yaml",
            )
        elif (
            state.active_phase in phases_by_id
            and modules_to_phase[state.active_module] != state.active_phase
        ):
            _add_error(
                issues,
                "INVALID_ACTIVE_MODULE",
                "state.yaml",
                (
                    f"active_module '{state.active_module}' belongs to phase "
                    f"'{modules_to_phase[state.active_module]}', not '{state.active_phase}'"
                ),
            )

    # 4. State -> Wiki cross-references
    if state is not None:
        for review_id in state.pending_reviews:
            if review_id not in concepts_by_id:
                _add_error(
                    issues,
                    "MISSING_PENDING_REVIEW",
                    "state.yaml",
                    f"pending_reviews entry '{review_id}' does not exist in wiki/",
                )


def _check_wiki_index(
    root: Path,
    valid_concepts: list[ConceptFrontmatter],
    issues: list[ValidationIssue],
) -> None:
    index_path = root / "wiki" / "index.md"
    expected = render_wiki_index(valid_concepts)
    if not index_path.is_file():
        _add_error(
            issues,
            "INDEX_OUT_OF_SYNC",
            "wiki/index.md",
            "wiki/index.md is missing; run 'uv run learn sync-index'",
        )
        return

    actual = index_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if actual != expected:
        _add_error(
            issues,
            "INDEX_OUT_OF_SYNC",
            "wiki/index.md",
            "wiki/index.md is out of sync with wiki frontmatter; run 'uv run learn sync-index'",
        )


def _iter_non_code_markdown_lines(text: str) -> list[tuple[int, str]]:
    """Return (1-based line_no, line) outside YAML frontmatter and fenced code blocks."""
    lines = text.splitlines()
    result: list[tuple[int, str]] = []
    idx = 0

    # Skip YAML frontmatter at top of file if properly closed.
    if lines and lines[0].strip() == "---":
        for closing_idx in range(1, len(lines)):
            if lines[closing_idx].strip() == "---":
                idx = closing_idx + 1
                break

    in_fence = False
    fence_char = ""
    fence_len = 0

    while idx < len(lines):
        line = lines[idx]
        line_no = idx + 1
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            idx += 1
            continue

        if not in_fence:
            result.append((line_no, line))
        idx += 1

    return result


def _strip_inline_code(line: str) -> str:
    return _INLINE_CODE_RE.sub("", line)


def _github_slug(heading_text: str) -> str:
    cleaned = _MD_LINK_IN_HEADING_RE.sub(r"\1", heading_text)
    cleaned = _HTML_TAG_RE.sub("", cleaned)
    cleaned = cleaned.replace("`", "").replace("**", "").replace("~~", "").replace("*", "")
    cleaned = cleaned.strip().lower()

    chars: list[str] = []
    for ch in cleaned:
        if ch in ("-", "_", " ") or unicodedata.category(ch)[0] in ("L", "N"):
            chars.append(ch)
    return "".join(chars).replace(" ", "-")


def _extract_heading_anchors(md_path: Path) -> set[str]:
    text = md_path.read_text(encoding="utf-8")
    anchors: set[str] = set()
    slug_counts: dict[str, int] = {}

    for _, line in _iter_non_code_markdown_lines(text):
        for html_match in _HTML_ANCHOR_RE.finditer(line):
            anchors.add(html_match.group(1).strip().lower())

        heading_match = _HEADING_RE.match(line)
        if not heading_match:
            continue
        base_slug = _github_slug(heading_match.group(1))
        if not base_slug:
            continue
        seen_count = slug_counts.get(base_slug, 0)
        slug = base_slug if seen_count == 0 else f"{base_slug}-{seen_count}"
        slug_counts[base_slug] = seen_count + 1
        anchors.add(slug)

    return anchors


def _parse_link_target(raw_target: str) -> str:
    cleaned = raw_target.strip()
    if cleaned.startswith("<") and ">" in cleaned:
        return cleaned[1 : cleaned.index(">")].strip()
    match = re.match(r"""^(\S+)(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?$""", cleaned)
    if match:
        return match.group(1)
    return cleaned


def _check_markdown_links(
    root: Path,
    root_resolved: Path,
    candidate_files: list[str],
    issues: list[ValidationIssue],
) -> None:
    anchor_cache: dict[Path, set[str]] = {}

    def _get_anchors(target_md: Path) -> set[str]:
        if target_md not in anchor_cache:
            anchor_cache[target_md] = _extract_heading_anchors(target_md)
        return anchor_cache[target_md]

    for rel in candidate_files:
        if not rel.lower().endswith(".md"):
            continue
        md_path = root / rel
        try:
            text = md_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        for line_no, raw_line in _iter_non_code_markdown_lines(text):
            line = _strip_inline_code(raw_line)

            for wiki_match in _WIKILINK_RE.finditer(line):
                _add_error(
                    issues,
                    "FORBIDDEN_WIKILINK",
                    rel,
                    (
                        f"Line {line_no}: forbidden [[wikilink]] syntax '{wiki_match.group(0)}'; "
                        "use standard relative Markdown links"
                    ),
                )

            for link_match in _INLINE_LINK_RE.finditer(line):
                target = _parse_link_target(link_match.group(1))
                if not target or _SCHEME_RE.match(target):
                    continue

                if "#" in target:
                    raw_path_part, raw_anchor = target.split("#", 1)
                else:
                    raw_path_part, raw_anchor = target, ""

                path_part = unquote(raw_path_part)
                anchor_part = unquote(raw_anchor).strip().lower()

                if path_part == "":
                    target_path = md_path.resolve()
                else:
                    target_path = (md_path.parent / path_part).resolve()
                    if not target_path.is_relative_to(root_resolved):
                        _add_error(
                            issues,
                            "LINK_ESCAPES_ROOT",
                            rel,
                            f"Line {line_no}: link target '{target}' escapes repository root",
                        )
                        continue
                    if not target_path.exists():
                        _add_error(
                            issues,
                            "BROKEN_LINK",
                            rel,
                            f"Line {line_no}: broken local link '{target}'",
                        )
                        continue

                if anchor_part and target_path.is_file() and target_path.suffix.lower() == ".md":
                    anchors = _get_anchors(target_path)
                    if anchor_part not in anchors:
                        _add_error(
                            issues,
                            "BROKEN_ANCHOR",
                            rel,
                            f"Line {line_no}: missing heading anchor '#{raw_anchor}' in '{target}'",
                        )


def _check_public_safety(
    root: Path,
    candidate_files: list[str],
    issues: list[ValidationIssue],
) -> None:
    for rel in candidate_files:
        file_path = root / rel
        name = file_path.name

        if (name == ".env" or name.startswith(".env.")) and name != ".env.example":
            _add_error(
                issues,
                "FORBIDDEN_ENV_FILE",
                rel,
                f"Tracked/non-ignored environment file '{rel}' must not be committed",
            )

        if file_path.suffix.lower() in FORBIDDEN_WEIGHT_EXTENSIONS:
            _add_error(
                issues,
                "FORBIDDEN_WEIGHT_FILE",
                rel,
                f"Model weight/checkpoint file '{rel}' must not be committed to public repo",
            )

        try:
            size_bytes = file_path.stat().st_size
        except OSError:
            continue

        if size_bytes > MAX_PUBLIC_FILE_BYTES:
            size_mb = size_bytes / (1024 * 1024)
            _add_error(
                issues,
                "FILE_TOO_LARGE",
                rel,
                f"File size {size_mb:.2f} MB exceeds 5.00 MB public repo limit",
            )
            continue

        try:
            raw_bytes = file_path.read_bytes()
        except OSError:
            continue

        if b"\x00" in raw_bytes[:8192]:
            continue

        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            continue

        reported_labels: set[str] = set()
        for line_no, line in enumerate(text.splitlines(), start=1):
            for label, pattern in SECRET_PATTERNS:
                if label in reported_labels:
                    continue
                if pattern.search(line):
                    reported_labels.add(label)
                    _add_error(
                        issues,
                        "FORBIDDEN_SECRET",
                        rel,
                        f"Line {line_no}: potential secret detected ({label})",
                    )


def validate_repo(root: Path) -> ValidationReport:
    """Run all 6 deterministic validation suites against a Learning OS repository."""
    root_resolved = root.resolve()
    issues: list[ValidationIssue] = []

    candidate_files = _discover_candidate_files(root_resolved)

    _, state, plan = _check_core_yaml(root_resolved, issues)
    concepts_by_id, concept_paths, valid_concepts = _check_wiki_files(
        root_resolved,
        root_resolved,
        candidate_files,
        issues,
    )
    _check_cross_refs_and_dag(concepts_by_id, concept_paths, state, plan, issues)
    _check_wiki_index(root_resolved, valid_concepts, issues)
    _check_markdown_links(root_resolved, root_resolved, candidate_files, issues)
    _check_public_safety(root_resolved, candidate_files, issues)

    error_count = sum(1 for issue in issues if issue.severity == "error")
    warning_count = sum(1 for issue in issues if issue.severity == "warning")
    return ValidationReport(
        ok=error_count == 0,
        error_count=error_count,
        warning_count=warning_count,
        issues=issues,
    )
