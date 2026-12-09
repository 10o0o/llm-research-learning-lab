# Compound Learnings — ralph/llm-learning-os

- **Date:** 2026-12-09
- **Branch:** `ralph/llm-learning-os`

## Codebase Patterns
- Python 3.12 via `uv` (`pyproject.toml` + `uv.lock`); `gpu` extra uses explicit `pytorch-cu130` index and is excluded from default `uv sync` / `make check`.
- `make check` runs `uv run ruff check src tests`, `uv run mypy src tests` (strict), and `uv run pytest`.
- Worktree `.git` resides in parent repo; `git add` / `git commit` need unsandboxed execution when worktree `.git/index.lock` is read-only inside sandbox.

## Story Learnings
- **US-001**: Kept `gpu` extra out of `[dependency-groups] dev` so `uv sync` and `make check` stay lightweight (~0.03s test run).
- **US-002**: Ruff `UP047` requires PEP 695 generic syntax (`def fn[T: BaseModel](...)`) on Python 3.12; `StrictInt` prevents `bool` coercion on integer bounds like `confidence`.
- **US-003**: Secret regexes must require realistic token lengths (e.g., `sk-[A-Za-z0-9_-]{20,}`) and tests should construct secret strings via concatenation so docs/tests never trigger self-scan false positives; `.agents/references/official-course-policies.md` still has 2 legacy links (`../../STATE.md`, `../../docs/external-practice.md`) to clean up before US-005 `validate_repo(REPO_ROOT)`.
- **US-004**: Computing previous pass interval from `(next_review - last_reviewed).days` keeps `ConceptFrontmatter` strictly `extra='forbid'` without schema changes while supporting deterministic `3/7/14/30/60d` progression.
- **US-005**: Running `uv run learn validate` early surfaced 10 legacy links in `README.md` alongside the 2 in `official-course-policies.md`; replacing `README.md` with a clean transitional index unblocked zero-error repo validation prior to US-006's full rewrite.
- **US-006**: Staging newly created `.md` files before running `make check` ensures `uv run learn validate` (`git ls-files`) validates all new skill links and frontmatter before commit.

## Evaluator Findings
- **[Minor][security] `src/learning_os/cli.py:513 (wiki.py:96-103)`** — record-review passes the raw `id` argument to find_concept_file without a kebab-case check. An id like `../../x` resolves outside wiki/<category>/, and if that file has valid concept frontmatter it gets rewritten. new-concept validates the id only after the existence probe. -> Validate the id against KEBAB_CASE_PATTERN, or require resolved path.is_relative_to(root/'wiki'), before any lookup or write.
- **[Minor][spec] `src/learning_os/validator.py:330-375`** — State cross-refs check active_phase, active_module and pending_reviews, but not that state.active_lab exists. plan.yaml lab_dir and target_concepts are not checked either; several lab_dir paths, such as labs/04-systems-and-research, don't exist yet. -> Optionally add an existence check (error or warning) for state.active_lab, and a warning-level check for plan module target_concepts and lab_dir.
- **[Minor][quality] `src/learning_os/validator.py:202-209`** — Wiki notes nested deeper than wiki/<category>/*.md are silently skipped by frontmatter and schema validation. -> Flag nested .md files under wiki categories, or document that the layout is flat.
- **[Info][quality] `scripts/ralph/.gitignore (working tree), .serena/ (untracked)`** — There are uncommitted Ralph harness edits (adds logs/) and an untracked .serena/ directory. Neither is part of the stories. .serena/ is currently scanned by validate because it is untracked and not ignored. -> Commit or discard the scripts/ralph/.gitignore change, and consider ignoring /.serena/.

## AGENTS.md Promotion Candidates
- [ ] Python 3.12 via `uv` (`pyproject.toml` + `uv.lock`); `gpu` extra uses explicit `pytorch-cu130` index and is excluded from default `uv sync` / `make check`.
- [ ] `make check` runs `uv run ruff check src tests`, `uv run mypy src tests` (strict), and `uv run pytest`.
- [ ] Worktree `.git` resides in parent repo; `git add` / `git commit` need unsandboxed execution when worktree `.git/index.lock` is read-only inside sandbox.
- [ ] **[Minor][security] `src/learning_os/cli.py:513 (wiki.py:96-103)`** — record-review passes the raw `id` argument to find_concept_file without a kebab-case check. An id like `../../x` resolves outside wiki/<category>/, and if that file has valid concept frontmatter it gets rewritten. new-concept validates the id only after the existence probe. -> Validate the id against KEBAB_CASE_PATTERN, or require resolved path.is_relative_to(root/'wiki'), before any lookup or write.
