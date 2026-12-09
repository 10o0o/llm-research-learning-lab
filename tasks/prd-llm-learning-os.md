# PRD: Personal LLM Learning OS (Clean-Slate Redesign)

## 1. Introduction / Overview

현재 저장소(`10o0o/llm-research-learning-lab`)는 여러 차례 구조 변경을 거치며 세 가지 치명적 문제가 누적되었다:
1. **Context Rot (AI 기억 상실)**: `STATE.md`가 1,524줄(156KB)짜리 append-only 일기장으로 비대해져 에이전트가 이전 맥락을 놓치거나 낡은 진도로 회귀한다.
2. **지식 축적 및 수준 추적 부재**: 지식 베이스가 폐기되어 어떤 개념을 이해했고 어디서 막혔는지 구조화된 기록이 없고, AI가 학습자 수준에 맞춰 커리큘럼을 조정할 수 없다.
3. **실습 파편화 및 관료적 규칙**: 실습 코드가 10개 이상의 외부 레포로 분산되어 컨텍스트가 끊기고, 장황한 `AGENTS.md`(115줄)가 에이전트 성능을 저해한다.

이 PRD는 기존 진도와 구 문서를 안전하게 백업한 뒤, **Karpathy LLM Wiki 패턴 + Anthropic Context Engineering / Skill Formation 연구 + 결정론적 검증 CLI(`learn`)**를 결합한 **Personal LLM Learning OS**로 저장소를 완전 백지 재구축하는 설계 명세다.

---

## 2. Goals

- **AI 기억력 보장 (Zero Context Rot)**: 현재 상태(`state.yaml`, 60줄 이하 덮어쓰기 전용), 누적 지식(`wiki/` + 자동 생성 `wiki/index.md`), 과거 이력(`logs/`, 기본 미로드)을 물리적으로 분리한다.
- **수준 기반 적응형 학습**: 모든 개념 노트에 `mastery`, `confidence`, `prerequisites`, `next_review`, `misconceptions` 메타데이터를 기록하고, CLI와 AI 스킬이 이를 읽어 복습 출제 및 커리큘럼 보강을 자동 제안한다.
- **단일 North Star 트랙 고정**: 로컬 RTX 5060 Laptop GPU(8GB VRAM)를 활용해 **LLM 코어·리서치 단일 트랙(4단계 마일스톤)**을 백지에서 체계적으로 수행한다.
- **올인원 통합 + 공개 안전성 유지**: `wiki/`, `curriculum/`, `labs/`를 단일 **PUBLIC** 저장소에 통합하되, 스키마·링크·선수개념 DAG·시크릿/가중치 파일 유출을 `learn validate`와 CI가 결정론적으로 차단한다.
- **GitHub + Obsidian 겸용**: 모든 `wiki/` 문서는 표준 상대 Markdown 링크 + YAML frontmatter를 사용해 GitHub 웹 렌더링, Obsidian 그래프/백링크, 자동 링크 검증을 모두 100% 만족한다.
- **초경량 멀티 에이전트 하네스**: `AGENTS.md`를 80줄 이내로 유지(`CLAUDE.md -> AGENTS.md`)하고, 세부 튜터링 절차는 4개의 온디맨드 Skill(`.agents/skills/`)로 분리한다.

---

## 3. User Stories

### US-001: Python 프로젝트 스캐폴드, Makefile, 공개 안전 `.gitignore`, 구 문서 백지 정리
**Tier:** standard
**Description:** As a learner and maintainer, I want a clean `uv`-managed Python 3.12 project scaffold with deterministic `Makefile` checks, public-safe `.gitignore`, and legacy hub documents removed so that every subsequent story builds on a fast, verified baseline.

**Acceptance Criteria:**
- [ ] `.python-version` is pinned to `3.12` and `pyproject.toml` defines package `learning-os` (`requires-python = ">=3.12,<3.13"`), core dependencies (`pydantic>=2.10`, `pyyaml>=6.0`), dev dependency group (`pytest`, `ruff`, `mypy`, `types-PyYAML`), optional `[project.optional-dependencies] gpu` group for local CUDA PyTorch labs (excluded from default `uv sync`), and console entry point `learn = "learning_os.cli:main"`
- [ ] `uv.lock` is generated via `uv sync` and `uv run learn --help` exits 0
- [ ] `src/learning_os/__init__.py` and initial `src/learning_os/cli.py` exist with typed CLI entry point
- [ ] Root `Makefile` (`.DEFAULT_GOAL := help`) provides `setup`, `setup-gpu`, `lint`, `typecheck`, `test`, `check` targets (`make check` runs `ruff check`, `mypy src tests`, `pytest`)
- [ ] Root-anchored `.gitignore` preserves local private paths (`/private`, `/materials/private`, `/practice/private`, `/runtime`, `.venv`, `.env`, `.env.*`, `!.env.example`) and blocks model weights/checkpoints (`*.pt`, `*.pth`, `*.safetensors`, `*.bin`, `*.gguf`, `*.ckpt`, `*.onnx`)
- [ ] `.env.example` contains only empty canonical secret placeholders (zero non-secret URLs/paths or real prefixes)
- [ ] Legacy tracked hub docs (`ROADMAP.md`, `CURRICULUM.md`, `STATE.md`, `docs/external-practice.md`, `docs/plans/project-based-learning.md`, `docs/plans/project-based-learning-implementation.md`, `.agents/skills/study-session/`, `scripts/check_links.py`, `scripts/test_check_links.py`) are removed; `archive/README.md` is updated with pre-reset Git tag/commit recovery pointers; `.agents/references/official-course-policies.md` is retained for public-repo academic policy
- [ ] Transitional lean root `AGENTS.md` (<= 80 lines) includes `- Fast Check: \`make check\`` so automated harnesses detect the check command immediately, and `CLAUDE.md -> AGENTS.md` symlink remains intact
- [ ] `tests/test_project_scaffold.py` verifies `learn --help`, `.gitignore` rules, and `.env.example` hygiene
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

### US-002: 핵심 스키마 Pydantic v2 모델 및 YAML/Frontmatter 파서 구현
**Tier:** standard
**Description:** As a developer, I want strict Pydantic v2 models (`extra="forbid"`) and Markdown YAML frontmatter round-trip utilities so that `profile.yaml`, `state.yaml`, `curriculum/plan.yaml`, and `wiki/**/*.md` cannot silently drift or accept malformed fields.

**Acceptance Criteria:**
- [ ] `src/learning_os/models.py` defines strict frozen Pydantic models (`ConfigDict(extra="forbid", frozen=True)`):
  - `LearnerProfile` (`north_star`, `background`, `hardware`, `weekly_hours`, `tutor_style: Literal["balanced", "socratic", "accelerated"]`, `public_repo: bool`)
  - `LearningState` (`updated_at: date`, `active_phase: str`, `active_module: str`, `active_lab: str`, `next_action: str`, `blocked_on: list[str]`, `recent_focus: list[str]` max 5 items, `pending_reviews: list[str]`)
  - `CurriculumPlan` (`track_name`, `phases` -> `modules` with `id`, `title`, `status: Literal["locked", "active", "completed", "skipped"]`, `primary_source`, `lab_dir`, `target_concepts: list[str]`, `definition_of_done: str`) enforcing unique phase/module IDs
  - `ConceptFrontmatter` (`id` kebab-case regex, `title`, `category: Literal["concepts", "patterns", "pitfalls"]`, `summary` max 160 chars, `prerequisites: list[str]`, `mastery: Literal["unseen", "exposed", "implemented", "explained", "solid"]`, `confidence: int` 1..5, `last_reviewed: date | None`, `next_review: date | None`, `misconceptions: list[str]`, `lab_refs: list[str]`, `sources: list[str]`)
- [ ] `src/learning_os/parser.py` provides typed helpers `load_yaml_file`, `parse_markdown_frontmatter`, `dump_markdown_frontmatter`, and `count_file_lines` preserving Markdown bodies on round-trip
- [ ] `tests/test_models.py` tests valid loading, unknown field rejection (`extra="forbid"`), invalid enums/kebab-case/confidence bounds, duplicate module IDs, and frontmatter parse-dump round-trip
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

### US-003: 결정론적 검증 엔진 (`learn validate`: 스키마·60줄 상한·링크·선수개념 DAG·공개 안전)
**Tier:** hard
**Description:** As a learner maintaining a public AI-assisted learning repo, I want `uv run learn validate` to deterministically catch state bloat, schema errors, prerequisite cycles, stale wiki indexes, broken links, and accidental secret/weight commits before they corrupt the workspace.

**Acceptance Criteria:**
- [ ] `src/learning_os/validator.py` implements `validate_repo(root: Path) -> ValidationReport` returning structured `ValidationIssue(severity, code, path, message)` items across 6 check suites:
  1. **Core YAML & State Line Cap**: validates `profile.yaml`, `state.yaml` (hard error if `state.yaml` exceeds 60 lines), and `curriculum/plan.yaml`
  2. **Wiki Frontmatter & Naming**: validates all `wiki/{concepts,patterns,pitfalls}/*.md` files, enforcing filename stem == `frontmatter.id`, unique IDs, and existing `lab_refs` paths when specified
  3. **Cross-Reference & Prerequisite DAG**: verifies every `prerequisites` ID exists in `wiki/`, detects cycles in the prerequisite graph via DFS/topological sort, verifies `state.yaml`'s `active_phase`/`active_module` exist in `curriculum/plan.yaml`, and verifies `pending_reviews` exist in `wiki/`
  4. **Wiki Index Drift Check**: verifies `wiki/index.md` matches the deterministically generated index content (reports `INDEX_OUT_OF_SYNC` if drifted)
  5. **Local Markdown Link & Anchor Check**: scans Git-tracked + non-ignored `*.md` files (excluding `.gitignore`d private files and fenced code blocks), catches missing local targets, paths escaping repo root, missing `#heading` anchors, and forbids `[[wikilinks]]` syntax outside code blocks so GitHub + Obsidian compatibility is enforced
  6. **Public Safety Guardrail**: inspects Git-tracked (and non-ignored) files to reject forbidden secret token patterns (`sk-`, `ghp_`, `github_pat_`, `AKIA`, `BEGIN .* PRIVATE KEY`), tracked `.env` files (excluding `.env.example`), tracked weight extensions (`*.pt`, `*.pth`, `*.safetensors`, `*.bin`, `*.gguf`, `*.ckpt`, `*.onnx`), and files > 5 MB
- [ ] `src/learning_os/wiki.py` provides shared deterministic `render_wiki_index(concepts)` function used by both validator and index sync
- [ ] `learn validate [--root PATH] [--json]` is wired into `src/learning_os/cli.py` and exits `0` when error count is 0, `1` otherwise
- [ ] `tests/test_validator.py` covers every failure mode using isolated `tmp_path` Git repos (including verifying `.gitignore`d private files do NOT trigger false positives)
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

### US-004: 위키 인덱스 생성, 간격 복습 스케줄러 및 학습자 대시보드 CLI (`sync-index`, `status`, `review-due`, `new-concept`, `record-review`)
**Tier:** standard
**Description:** As a learner working with AI agents, I want deterministic CLI subcommands to regenerate `wiki/index.md`, inspect current status and due reviews, scaffold new concept notes, and record Feynman review outcomes so that progress and spaced repetition stay accurate without manual bookkeeping.

**Acceptance Criteria:**
- [ ] `src/learning_os/scheduler.py` implements deterministic spaced-repetition interval calculation (`compute_next_review(current_mastery, result, review_date, prev_interval_days)`):
  - `fail`: resets interval to `+1` day, keeps or demotes mastery ceiling appropriately without erasing `implemented` history
  - `partial`: schedules `+3` days
  - `pass`: advances interval ladder (`3 -> 7 -> 14 -> 30 -> 60` days) and promotes mastery when requested/eligible
- [ ] `learn sync-index [--root PATH]` deterministically regenerates `wiki/index.md` grouped by `concepts`, `patterns`, `pitfalls` with relative Markdown links, `mastery`, `next_review`, 1-line `summary`, and mastery tier counts
- [ ] `learn review-due [--root PATH] [--date YYYY-MM-DD] [--json]` lists concepts due on or before `date` (`next_review <= date`) sorted by urgency (most overdue first, then lowest mastery, then most misconceptions)
- [ ] `learn status [--root PATH] [--date YYYY-MM-DD] [--json]` outputs a compact summary (<= 40 lines in text mode) with North Star, active phase/module, `next_action`, mastery tier counts, top due reviews, and active misconceptions
- [ ] `learn new-concept <id> --title <title> --category <concepts|patterns|pitfalls> [--summary ...] [--prereq ...] [--root PATH]` creates a valid concept note with standard Korean study template sections (`## 핵심 직관`, `## 수식 / Shape / 메커니즘`, `## 코드 연결`, `## 내가 헷갈렸던 지점`, `## 출처`) and runs `sync-index`
- [ ] `learn record-review <id> --result <pass|partial|fail> [--mastery ...] [--confidence 1-5] [--misconception ...] [--clear-misconception ...] [--date YYYY-MM-DD] [--root PATH]` updates the concept's YAML frontmatter in place while preserving Markdown body and runs `sync-index`
- [ ] `Makefile` adds `validate`, `sync-index`, and `status` targets
- [ ] `tests/test_cli_commands.py` tests all 5 subcommands (including `--json` outputs, idempotent `sync-index`, `new-concept` -> `validate` pass, and `record-review` date/mastery/misconception updates)
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

### US-005: 백지 LLM 코어·리서치 단일 트랙 콘텐츠 부트스트랩 (`profile`, `state`, `curriculum`, `wiki`, `labs`, `logs`)
**Tier:** standard
**Description:** As a learner starting fresh on the LLM Core & Research track, I want clean initial configuration, 4-phase curriculum, starter wiki concepts, lab workspace layout, and session log directory so that I can begin Phase 1 immediately with zero legacy clutter.

**Acceptance Criteria:**
- [ ] `profile.yaml` defines the single North Star (`LLM Core & Research Engineer`), local hardware (`NVIDIA GeForce RTX 5060 Laptop GPU, 8GB VRAM`), `tutor_style: balanced`, `public_repo: true`, and learner preferences
- [ ] `curriculum/goal.md` documents the 4-phase LLM Core & Research North Star, milestone Definition of Done, and public-repo academic policy (official course solutions such as Stanford CS336 stay out of public commits)
- [ ] `curriculum/plan.yaml` defines the clean 4-phase single-track spine with zero legacy Zoomcamp/Raschka progress carried over:
  - Phase 1 (`phase-1-foundations`): Neural Nets & PyTorch Core (`micrograd` scalar autograd -> `makemore` tensor/MLP/gradients/BatchNorm)
  - Phase 2 (`phase-2-llm-core`): BPE Tokenizer & GPT From Scratch (`minbpe` Step 1 -> Raschka *LLMs from Scratch* Ch.2–7 pretraining & fine-tuning on RTX 5060)
  - Phase 3 (`phase-3-reasoning-fullstack`): Reasoning Models & Full-Stack Pipeline (Raschka *Build a Reasoning Model (From Scratch)* -> Karpathy `nanochat` walkthrough & mini-experiment)
  - Phase 4 (`phase-4-systems-research`): Systems & Research Foundations (Stanford CS336 selected core concepts -> Hugging Face `smol-course` / *Ultra-Scale Playbook* -> 1 mini paper reproduction)
- [ ] `state.yaml` (strictly <= 40 lines) initializes cleanly at Phase 1 Module 1 (`p1-m1-autograd`) with one concrete `next_action` and empty `blocked_on`
- [ ] Starter `wiki/concepts/` seed notes (`autograd.md`, `backpropagation.md`, `cross-entropy-loss.md`) exist with valid frontmatter (`mastery: unseen`), prerequisite chain (`autograd` -> `backpropagation` -> `cross-entropy-loss`), and `wiki/index.md` is generated via `uv run learn sync-index`
- [ ] `wiki/patterns/.gitkeep`, `wiki/pitfalls/.gitkeep`, `labs/README.md`, `labs/01-foundations/README.md`, `logs/README.md`, and `logs/2026-12.md` exist with clear instructions (including `make setup-gpu` for RTX 5060 CUDA and keeping weights/datasets untracked)
- [ ] `Makefile` `check` target now runs `ruff check`, `mypy src tests`, `pytest`, AND `uv run learn validate`
- [ ] `tests/test_repo_integrity.py` runs `validate_repo(REPO_ROOT)` against the actual repository and asserts zero errors
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

### US-006: 초경량 에이전트 하네스 (`AGENTS.md`, 4개 온디맨드 Skill, CI 워크플로우, `README.md`)
**Tier:** standard
**Description:** As a learner using Antigravity, Claude Code, or Codex across sessions, I want a concise `AGENTS.md` (<= 80 lines), 4 progressive-disclosure tutoring skills, updated GitHub Actions CI, and a clear root `README.md` so that every AI session reliably loads context, teaches effectively, and keeps the repo healthy.

**Acceptance Criteria:**
- [ ] Root `AGENTS.md` is strictly <= 80 lines, written in Korean, and specifies:
  - Balanced Tutor Policy (explain concepts deeply with intuition/numbers/shapes; learner writes & runs core lab code; 3-minute Feynman/debugging check gates `explained`/`solid`; never append logs to `state.yaml`; public-repo safety)
  - Session startup protocol (`uv run learn status` + read `profile.yaml`, `state.yaml`, `wiki/index.md`; do NOT read `logs/` by default)
  - Exact verification commands including `- Fast Check: \`make check\`` and `- Full Check: \`make check\``
  - On-demand skills index pointing to `.agents/skills/`
- [ ] `CLAUDE.md -> AGENTS.md` and `.claude/skills -> ../.agents/skills` symlinks exist and resolve cleanly
- [ ] 4 concise on-demand skills exist under `.agents/skills/` with valid YAML frontmatter (`name`, `description`):
  - `.agents/skills/study-start/SKILL.md`: session startup, `learn status` & `learn review-due`, review warm-up, presenting today's single scope & source link
  - `.agents/skills/study-wrap/SKILL.md`: 3-min Feynman/debugging check (1–2 questions) -> `learn new-concept`/`learn record-review` -> compile concept updates into `wiki/` -> overwrite `state.yaml` (<= 60 lines) -> append concise summary to `logs/YYYY-MM.md` -> run `uv run learn sync-index && uv run learn validate`
  - `.agents/skills/curriculum-adapt/SKILL.md`: inspect mastery distribution & recurring `misconceptions`, propose targeted prerequisite/pace edits to `curriculum/plan.yaml` (only apply after learner approval), validate
  - `.agents/skills/wiki-lint/SKILL.md`: periodic Karpathy-style lint pass (`learn validate`, detect stale/orphan notes, reconcile contradictions, verify links & index sync)
- [ ] `.github/workflows/validate.yml` runs on push/PR/dispatch using `astral-sh/setup-uv`, `uv sync --frozen` (lightweight CPU only, no GPU extra), `make check`, and `git diff --check`
- [ ] Root `README.md` clearly explains the Learning OS architecture, 4-phase LLM Core track, Quick Start (`make setup`, `make setup-gpu`, `uv run learn status`), Obsidian usage, and link to `archive/README.md`
- [ ] `tests/test_repo_integrity.py` asserts `AGENTS.md` <= 80 lines, contains `Fast Check`, symlinks resolve, all 4 skills have valid `name`/`description` frontmatter, and `make check` (including `uv run learn validate`) passes with 0 errors
- [ ] Typecheck passes (`uv run mypy src tests`)
- [ ] Tests pass (`make check`)

---

## 4. Functional Requirements

- **FR-1 (State-Knowledge-Log Separation)**: `state.yaml` MUST be overwrite-only and strictly <= 60 lines; historical session records MUST live exclusively in `logs/YYYY-MM.md`; conceptual knowledge MUST live exclusively in `wiki/{concepts,patterns,pitfalls}/*.md`.
- **FR-2 (Deterministic Wiki Catalog)**: `wiki/index.md` MUST be deterministically generated by `uv run learn sync-index` from frontmatter metadata; manual drift MUST fail `uv run learn validate`.
- **FR-3 (Strict Schema Validation)**: `profile.yaml`, `state.yaml`, `curriculum/plan.yaml`, and all `wiki/` YAML frontmatter MUST validate against Pydantic v2 models with `extra="forbid"`.
- **FR-4 (Prerequisite DAG Integrity)**: All `prerequisites` references in `wiki/` MUST point to existing concept IDs and form an acyclic graph (DAG); cycles or dangling IDs MUST fail validation.
- **FR-5 (GitHub + Obsidian Standard Links)**: All internal links across tracked Markdown documents MUST use standard relative Markdown links (`[label](relative/path.md#anchor)`); `[[wikilinks]]` syntax outside fenced code blocks MUST fail validation.
- **FR-6 (Public Repository Safety)**: `learn validate` MUST reject tracked secret patterns, tracked `.env` files (other than `.env.example`), tracked model weights (`*.pt`, `*.pth`, `*.safetensors`, `*.bin`, `*.gguf`, `*.ckpt`, `*.onnx`), and tracked files larger than 5 MB, while respecting `.gitignore` for local private directories.
- **FR-7 (Spaced Repetition Scheduling)**: `learn record-review` MUST deterministically compute `next_review` intervals (`fail` -> +1d, `partial` -> +3d, `pass` -> 3d/7d/14d/30d/60d progression), record/clear `misconceptions`, and re-sync `wiki/index.md`.
- **FR-8 (Agent Context Hygiene)**: Root `AGENTS.md` MUST stay <= 80 lines and delegate multi-step procedures to `.agents/skills/{study-start,study-wrap,curriculum-adapt,wiki-lint}/SKILL.md`.
- **FR-9 (Lightweight CI vs Local GPU Separation)**: Default `uv sync` and GitHub Actions CI MUST install only lightweight Python tooling (no CUDA PyTorch download); local RTX 5060 GPU labs MUST use an explicit optional extra (`make setup-gpu` -> `uv sync --extra gpu`).
- **FR-10 (Zero Loss of Local Private Assets)**: Reset operations MUST NOT modify or delete `.gitignore`d local directories (`materials/private/`, `practice/private/`) or sibling repositories under `/home/jake/workspace/learning/`.

---

## 5. Non-Goals (Out of Scope)

- No web UI, Astro static site, GitHub Pages deployment, or browser dashboard (retired previously to avoid distracting from actual LLM study).
- No vector database, embedding server, or external RAG infrastructure (Karpathy's `index.md` + local search covers hundreds of notes cleanly).
- No migration or modification of existing sibling repositories (`raschka-llm-study`, `tokenizer-learning-lab`, `fastapi-docs-assistant`, etc.) or old Zoomcamp/Raschka progress.
- No automated LLM API calls inside the `learn` CLI itself (the CLI is 100% deterministic, offline, fast, and zero-cost; reasoning happens in the interactive AI coding agent).
- No pre-filled lab solution code under `labs/` (learners implement lab code themselves during study sessions).

---

## 6. Technical Considerations

- **Python Environment**: Follows `python-project-kit` conventions — single root `.venv` managed by `uv`, `.python-version` pinned to `3.12`, `requires-python = ">=3.12,<3.13"` for compatibility with PyTorch cu130 wheels on the local RTX 5060 Laptop GPU (8GB VRAM).
- **GPU Extra Configuration**: Declare `[project.optional-dependencies]` `gpu = ["torch", "numpy", "tiktoken"]` with explicit PyTorch cu130 index (`explicit = true`) in `pyproject.toml`, keeping `[dependency-groups] dev` free of `gpu` so CI and `make check` stay under ~2 seconds.
- **Deterministic Check Gate for Ralph**: `AGENTS.md` includes `- Fast Check: \`make check\`` so `ralph` auto-detects and enforces lint + typecheck + tests + repo validation on every story.
- **Pre-Run Git Archive Note**: Before launching `ralph` from `main`, commit any pending `STATE.md` changes and create lightweight/annotated archive tag `archive/v1-before-os-reset` so the pre-reset tree remains recoverable in Git history.
- **Gitignore Alignment**: `scripts/ralph/.gitignore` ignores `prd.json`, `progress.txt`, `eval-report.md`, `.last-branch`, `.last-prd.json`, and `archive/` so merging `ralph/llm-learning-os` into `main` produces zero runtime file conflicts.

---

## 7. Success Metrics

- **Startup Context Budget**: Combined size of `AGENTS.md` + `profile.yaml` + `state.yaml` + `wiki/index.md` stays under **250 lines** at bootstrap (down from 1,640+ lines / 156KB).
- **Validation Speed**: `make check` (`ruff` + `mypy` + `pytest` + `learn validate`) completes in **< 5 seconds** locally and on CPU GitHub Actions CI.
- **Zero Drift Guarantee**: Any schema violation, `state.yaml` > 60 lines, broken link, prerequisite cycle, stale `wiki/index.md`, or secret/weight leak fails `uv run learn validate` with exit code 1 and an actionable error code.
- **Cross-Agent Portability**: Fresh sessions in Antigravity, Claude Code, and Codex can run `uv run learn status` and pick up the exact active module, review queue, and misconceptions in a single step.

---

## 8. Open Questions

- None — all architectural, curriculum, visibility, tooling, and tutoring-policy decisions were resolved during `/grill-me`.
