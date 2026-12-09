# Personal LLM Learning OS

**LLM Core & Research Engineer** 단일 트랙을 위한 개인용 학습 운영체제(Learning OS)다.
AI 에이전트가 이전 맥락을 잊지 않고 내 수준에 맞춰 지식을 축적·복습·조정할 수 있도록, **상태(`state.yaml` ≤ 60줄) · 지식(`wiki/`) · 로그(`logs/`)의 물리적 분리**, **결정론적 Python CLI 검증·복습 스케줄러(`uv run learn`)**, 그리고 **초경량 멀티 에이전트 스킬**을 하나의 공개 저장소에 통합했다.

> **처음 사용하거나 상황별 학습법이 헷갈릴 때**: [실전 학습 가이드 (docs/study-guide.md)](docs/study-guide.md)에 하루 사이클, 8가지 상황별 AI 프롬프트, 간격 반복 규칙, Obsidian 설정, 문제 해결까지 모두 정리되어 있습니다.

---

## 지금 바로 공부 시작하기 (30초 가이드)

1. **환경 설치 (최초 1회)**
   ```bash
   make setup       # 경량 CLI·검증·테스트 환경 (uv, Python 3.12)
   make setup-gpu   # 로컬 RTX 5060 (8GB VRAM) PyTorch cu130 실습 환경 (GPU 실습 시)
   ```
2. **새 AI 대화창에서 세션 시작** (Antigravity · Claude Code · Codex 공용)
   - AI에게 **`"오늘 학습 시작하자"`**라고 말하면 `uv run learn status`와 기한 도래 복습을 확인한 뒤 오늘의 단일 작업을 안내합니다.
3. **공부 종료 시 5분 마무리**
   - AI에게 **`"오늘 학습 마무리하자"`**라고 말하면 짧은 Feynman 확인 → `wiki/` 컴파일·복습 예약 → `state.yaml` 덮어쓰기 → `logs/YYYY-MM.md` 요약 → `make check` 검증까지 마무리합니다.

---

## 저장소 아키텍처 & 문서 지도

| 레이어 | 경로 | 역할 |
|---|---|---|
| **실전 학습 가이드** | [docs/study-guide.md](docs/study-guide.md) | 하루 학습 사이클, 8가지 상황별 플레이북, CLI·Obsidian·트러블슈팅 매뉴얼 |
| **프로필 & 현재 상태** | [profile.yaml](profile.yaml), [state.yaml](state.yaml) | North Star, 하드웨어 제약(RTX 5060 8GB), 활성 모듈·단일 다음 행동 (`state.yaml` 60줄 상한) |
| **커리큘럼** | [curriculum/goal.md](curriculum/goal.md), [curriculum/plan.yaml](curriculum/plan.yaml) | 4단계 LLM 코어·리서치 목표, 모듈별 완료 기준(DoD), 공개 저장소 정책 |
| **지식 위키** | [wiki/index.md](wiki/index.md), `wiki/{concepts,patterns,pitfalls}/` | YAML frontmatter 기반 개념·패턴·오개념 노트와 자동 동기화 색인 |
| **실습 & 월별 로그** | [labs/README.md](labs/README.md), [logs/README.md](logs/README.md) | 단계별 직접 구현 실습 공간과 기본 미로드 월별 세션 요약 로그 |
| **결정론적 CLI** | `src/learning_os/` (`uv run learn`) | 스키마·선수 DAG·링크·공개 안전성 검증, 위키 색인 생성, 간격 반복 스케줄링 |
| **에이전트 하네스** | [AGENTS.md](AGENTS.md), `CLAUDE.md`, `.agents/skills/` | 41줄 초경량 시작 규칙과 4개 온디맨드 튜터 스킬 |
| **이전 기록 보관** | [archive/README.md](archive/README.md) | 리셋 전 v1 허브 및 과거 실습 복구 안내 (`archive/v1-before-os-reset`) |

---

## 4단계 LLM Core & Research 트랙

세부 모듈 목록과 완료 조건(DoD)은 [curriculum/goal.md](curriculum/goal.md)와 [curriculum/plan.yaml](curriculum/plan.yaml)에서 관리한다.

| Phase | 핵심 범위 & 공식 원자료 | 실습 디렉터리 |
|---|---|---|
| **Phase 1. Neural Foundations** | Karpathy `micrograd`(스칼라 Autograd) → `makemore`(Bigram, MLP, BatchNorm→LayerNorm/RMSNorm, WaveNet) | [labs/01-foundations/](labs/01-foundations/README.md) |
| **Phase 2. Modern LLM from Scratch** | Karpathy `minbpe`(Byte-level BPE) → Raschka *LLMs from Scratch* Ch.2–7 & Bonus (GPT → Llama 3 / Qwen3 Dense & MoE, RMSNorm·RoPE·SwiGLU·GQA·MLA) | `labs/02-llm-from-scratch/` |
| **Phase 3. Training, Post-Training & Reasoning** | Karpathy `nanochat`(Muon·WSD·End-to-End 미니 챗) → HF `smol-course`(SFT·DPO/ORPO·QLoRA·Synthetic·Eval, *VLM Optional*) → Raschka *Reasoning from Scratch*(Inference Scaling·GRPO·Distillation + Code Verifier) | `labs/03-reasoning-and-scale/` |
| **Phase 4. Systems, Inference & Research** | Stanford CS336 A2(Systems/Triton) & A3–A4(Scaling Laws/Data) *(비공개 외부 공간, A1/A5 Optional)* → Inference Systems(Roofline·KV Cache·Quantization·Speculative Decoding) → arXiv 논문 재현 & Ablation | `labs/04-systems-and-research/` |

---

## AI 에이전트 온디맨드 스킬

세션 중 아래처럼 자연어로 요청하면 해당 절차 스킬이 자동으로 로드된다.

| 스킬 | 이렇게 말하면 됩니다 | 하는 일 | 경로 |
|---|---|---|---|
| `study-start` | `"오늘 학습 시작하자"`, `"이어서 공부하자"` | `learn status`·복습 예정 확인 → 오늘 단일 작업 안내 | [SKILL.md](.agents/skills/study-start/SKILL.md) |
| `study-wrap` | `"오늘 학습 마무리하자"`, `"진도 저장해 줘"` | Feynman 확인 → `record-review`·위키 갱신 → `state.yaml`·월별 로그 마감 → `make check` | [SKILL.md](.agents/skills/study-wrap/SKILL.md) |
| `curriculum-adapt` | `"다음 모듈로 넘어가자"`, `"커리큘럼 조정하자"` | 모듈 완료/선수 보강/8GB VRAM·일정 변화에 맞춰 `plan.yaml`·`state.yaml` 조정 | [SKILL.md](.agents/skills/curriculum-adapt/SKILL.md) |
| `wiki-lint` | `"위키 린트 돌려줘"`, `"검증 오류 고쳐줘"` | frontmatter·인덱스·링크·DAG·공개 안전성 일괄 점검 및 복구 | [SKILL.md](.agents/skills/wiki-lint/SKILL.md) |

---

## 핵심 CLI 치트시트

```bash
# 현재 단계, 다음 행동, 숙달도, 복습 예정 대시보드
uv run learn status

# 기한이 도래한 Feynman 복습 목록 확인
uv run learn review-due

# 새 개념 노트 스캐폴딩 + wiki/index.md 자동 동기화
uv run learn new-concept <kebab-case-id> --title "Concept Title" --summary "One-line summary"

# Feynman 복습 결과 기록 (fail +1d / partial +3d / pass 3→7→14→30→60d)
uv run learn record-review <id> --outcome pass --confidence 4

# 위키 인덱스 수동 재생성
uv run learn sync-index

# 전체 결정론적 검증 (ruff + mypy + pytest + learn validate)
make check
```

세부 옵션(`--add-misconception`, `--clear-misconception`, `--prerequisite`, `--json` 등)은 [실전 학습 가이드 §4](docs/study-guide.md#4-learn-cli--makefile-완전-레퍼런스)를 참고한다.

---

## Obsidian 호환성 & 공개 저장소 안전

- **Obsidian 볼트 겸용**: 이 저장소 루트를 Obsidian 볼트로 바로 열 수 있다. 단, GitHub 웹 및 자동 링크 검증과의 100% 호환을 위해 **`Use [[Wikilinks]]`는 OFF**로 두고 표준 상대 경로 Markdown 링크(`[라벨](path.md)`)만 사용한다.
- **공개 저장소 이중 안전망**: 시크릿(`.env`, API 키), 모델 가중치(`*.pt`, `*.safetensors`, `*.gguf` 등), 5MB 초과 파일, 공식 과제 답안은 `.gitignore`와 `uv run learn validate`로 이중 차단한다. 공식 과정 정책은 [official-course-policies.md](.agents/references/official-course-policies.md)를 따른다.
- **과거 이력 복구**: 리셋 이전(v1) 문서와 실습 이력은 [archive/README.md](archive/README.md)의 Git 태그(`archive/v1-before-os-reset`)에서 언제든 복구할 수 있다.
