# Personal LLM Learning OS

**LLM Core & Research Engineer** 단일 트랙을 위한 개인용 학습 운영체제(Learning OS)다.
엄격한 YAML 상태 관리, Karpathy 스타일의 Markdown 지식 위키, 결정론적 Python CLI 검증·복습 스케줄러, 그리고 경량 멀티 에이전트 하네스를 하나의 공개 저장소에 결합한다.

## 아키텍처

| 레이어 | 경로 | 역할 |
|---|---|---|
| **프로필 & 상태** | [profile.yaml](profile.yaml), [state.yaml](state.yaml) | North Star, 하드웨어 제약(RTX 5060 8GB VRAM), 활성 모듈·단일 다음 행동 (`state.yaml` 60줄 상한) |
| **커리큘럼** | [curriculum/goal.md](curriculum/goal.md), [curriculum/plan.yaml](curriculum/plan.yaml) | 4단계 LLM 코어·리서치 트랙 목표, 모듈별 DoD, 공개 저장소 정책 |
| **지식 위키** | [wiki/index.md](wiki/index.md), `wiki/{concepts,patterns,pitfalls}/` | YAML frontmatter 기반 개념·패턴·주의점 노트와 자동 동기화 색인 |
| **실습 & 로그** | [labs/README.md](labs/README.md), [logs/README.md](logs/README.md) | 단계별 직접 구현 실습 공간과 월별 세션 요약 로그 |
| **결정론적 CLI** | `src/learning_os/` (`uv run learn`) | 스키마·선수 DAG·링크·공개 안전성 검증, 위키 색인 재생성, 간격 반복(Spaced Repetition) 스케줄링 |
| **에이전트 하네스** | [AGENTS.md](AGENTS.md), `CLAUDE.md`, `.agents/skills/` | Antigravity·Claude Code·Codex 공용 시작 프로토콜과 4개 온디맨드 튜터 스킬 |

## 4단계 학습 트랙

1. **Phase 1: Neural Foundations** — Karpathy `micrograd` (스칼라 Autograd) → `makemore` (Bigram, MLP, BatchNorm, WaveNet)
2. **Phase 2: LLM Architecture & Pretraining from Scratch** — Karpathy `minbpe` (Byte-level BPE) → Sebastian Raschka *Build a Large Language Model (From Scratch)* Ch.2–7 (Attention, GPT, Pretraining, Finetuning)
3. **Phase 3: Reasoning Models & End-to-End Training** — Sebastian Raschka *Build a Reasoning Model (From Scratch)* (RLVR, Inference-time Scaling) → Karpathy `nanochat` (End-to-End Mini Chat LLM)
4. **Phase 4: LLM Systems, Post-Training & Paper Reproduction** — Stanford CS336 (공식 정책에 따라 외부 비공개 공간 수행) → Hugging Face `smol-course` (SFT, DPO/ORPO, Eval) → 타깃 arXiv 논문 핵심 재현 및 Ablation

세부 모듈과 완료 조건(DoD)은 [curriculum/goal.md](curriculum/goal.md)와 [curriculum/plan.yaml](curriculum/plan.yaml)에서 확인한다.

## 빠른 시작

### 1. 환경 설치 (`uv`, Python 3.12)

```bash
# 기본 경량 CPU 환경 (CLI, 검증, 테스트)
make setup

# 로컬 RTX 5060 GPU 실습 환경 (PyTorch cu130 extra 포함)
make setup-gpu
```

### 2. 일상 학습 명령

```bash
# 현재 단계, 다음 행동, 복습 예정 개념 대시보드
uv run learn status

# 기한이 도래한 Feynman 복습 목록 확인
uv run learn review-due

# 새 개념 노트 스캐폴딩 + wiki/index.md 자동 동기화
uv run learn new-concept <kebab-case-id> --title "Concept Title" --summary "One-line summary"

# Feynman 복습 결과 기록 (fail +1d / partial +3d / pass 3→7→14→30→60d)
uv run learn record-review <id> --result pass --confidence 4

# 전체 검증 (ruff + mypy + pytest + learn validate)
make check
```

## Obsidian 호환성

이 저장소는 Obsidian 볼트로 바로 열어 탐색할 수 있도록 설계되었다.

- 모든 위키 노트는 표준 YAML frontmatter와 상대 경로 Markdown 링크(`[label](path.md)`)만 사용한다.
- `[[wikilink]]` 문법은 GitHub 및 외부 도구의 호환성을 위해 금지하며 `uv run learn validate`가 자동 검사한다.
- [wiki/index.md](wiki/index.md)는 `uv run learn sync-index`로 생성되는 Map of Content(MOC) 역할을 한다.

## 공개 저장소 안전 및 이력 보존

- 시크릿(`.env`), 모델 가중치(`*.pt`, `*.safetensors` 등), 5MB 초과 파일, 공식 과제 답안은 `.gitignore`와 `uv run learn validate`로 이중 차단한다. 공식 과정 정책은 [official-course-policies.md](.agents/references/official-course-policies.md)를 따른다.
- 리셋 이전의 구 학습 허브(v1) 문서와 실습 이력은 [archive/README.md](archive/README.md)에 안내된 Git 태그(`archive/v1-before-os-reset`)에서 언제든 복구할 수 있다.
