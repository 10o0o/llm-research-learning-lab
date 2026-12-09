# Personal LLM Learning OS — 실전 학습 가이드

이 문서는 이 저장소에서 **AI 에이전트와 함께 LLM 코어·리서치 단일 트랙을 꾸준히 공부하는 방법**을 상황별로 정리한 운영 매뉴얼이다.
세션이 끊기거나 오랜만에 돌아왔을 때 이 문서만 보면 바로 학습 사이클을 재개할 수 있다.

---

## 1. 이 시스템이 동작하는 원리 (4가지 설계 원칙)

과거 학습 기록이 무너졌던 원인(장문 상태 파일의 Context Rot, 지식 축적 부재, 실습 레포 파편화, 관료적 규칙)을 막기 위해 아래 4가지 장치를 강제한다.

1. **상태 · 지식 · 로그의 물리적 분리**
   - [state.yaml](../state.yaml): "지금 이 순간"만 담는 덮어쓰기 전용 파일 (**60줄 상한**, 초과 시 검증 실패).
   - [wiki/index.md](../wiki/index.md) + `wiki/{concepts,patterns,pitfalls}/`: Karpathy *LLM Wiki* 방식으로 누적·컴파일되는 개념 지식 베이스.
   - [logs/](../logs/README.md): 월별(`YYYY-MM.md`) append-only 이력. **세션 시작 시 AI가 읽지 않아** 컨텍스트 부패를 차단한다.
2. **초경량 에이전트 하네스 (Progressive Disclosure)**
   - [AGENTS.md](../AGENTS.md)는 80줄 이하(현재 41줄)로 유지하고, 세부 절차는 `.agents/skills/`의 4개 온디맨드 스킬로 분리한다.
   - `CLAUDE.md -> AGENTS.md`와 `.claude/skills -> ../.agents/skills` 심볼릭 링크를 통해 Antigravity, Claude Code, Codex 어느 도구로 열어도 동일하게 동작한다.
3. **균형형 튜터링 (Balanced Tutor — Anthropic *Skill Formation* 연구 반영)**
   - 개념·수식·tensor shape 질문에는 AI가 바로 충분히 설명한다.
   - 핵심 실습 코드 구현, 실행, 첫 결과 해석은 **학습자가 직접** 수행한다.
   - 단순 청취나 동의만으로 숙달도를 올리지 않고, 짧은 **Feynman 설명/디버깅 확인**을 통과해야 `explained`/`solid`로 승급한다.
4. **결정론적 안전망 (`uv run learn` + `make check`)**
   - AI의 기억력이나 규율에만 의존하지 않고, Python CLI가 스키마·60줄 상한·선수 지식 DAG·인덱스 동기화·링크·공개 안전성(시크릿/가중치/5MB)을 자동 검증한다.

---

## 2. 하루 학습 사이클 한눈에 보기

```mermaid
flowchart LR
    A["1. 세션 시작<br/>(study-start)<br/>새 대화창 권장"] --> B{"복습 기한 도래?<br/>(review-due)"}
    B -- 예 --> C["3분 Feynman 워밍업<br/>(record-review)"]
    B -- 아니오 --> D["2. 개념 이해 + labs/ 직접 구현<br/>(질문 · 힌트 · 코드 리뷰)"]
    C --> D
    D --> E["3. 세션 마무리 5분<br/>(study-wrap)<br/>Feynman → wiki → state → logs"]
    E --> F["4. 검증 & 커밋<br/>(make check → git commit)"]
```

> **핵심 습관**: 같은 채팅창에 며칠씩 이어서 쓰지 말고, **하루 또는 작업 단위가 바뀔 때마다 새 대화창**을 여세요. `state.yaml` + `wiki/index.md`가 얇게 유지되므로 새 대화창이 오히려 기억력과 추론 품질이 가장 좋습니다.

---

## 3. 상황별 실전 플레이북 (Case 1 ~ Case 8)

### Case 1. 매일 공부를 시작할 때 (`study-start`)

- **내가 AI에게 할 말**:
  > `"오늘 학습 시작하자"` / `"이어서 공부하자"` / `"오늘 뭐 할 차례야?"`
- **AI가 자동으로 수행하는 절차**:
  1. `uv run learn status` 실행
  2. [profile.yaml](../profile.yaml), [state.yaml](../state.yaml), [wiki/index.md](../wiki/index.md) 3개만 읽기 (`logs/` 미로드)
  3. 기한이 도래한 복습(`uv run learn review-due`)이 있으면 1~2개 개념으로 짧은 확인 질문 제안
  4. 현재 활성 모듈(`active_module`)과 오늘의 **단일 작업 1개**(`next_action`)를 3~5줄로 안내
- **내가 할 일**:
  - 복습이 있으면 3분 워밍업 먼저 답변
  - 안내된 개념 노트(`wiki/concepts/...`)와 공식 원자료(강의/책/논문)를 열고 [labs/](../labs/README.md)에서 착수

---

### Case 2. 개념 · 수식 · Tensor Shape가 이해되지 않을 때

- **내가 AI에게 할 말 (예시)**:
  > `"backprop에서 계산 그래프 위상 정렬이 왜 필요한지 숫자 3개짜리 예시로 설명해 줘"`
  > `"Multi-Head Attention에서 (B, T, C)를 head로 나눌 때 view와 transpose 순서가 왜 중요한지 예시 shape으로 설명해 줘"`
- **AI의 동작**:
  - 질문만 되묻지 않고 **직관 + 수식 + 작은 수치 예시 + 정확한 tensor shape**를 바로 설명한다.
- **진짜 내 실력으로 만드는 30초 습관**:
  - 설명을 읽고 고개만 끄덕이지 말고, **내 말로 2~3줄 요약해서 AI에게 검증**을 받는다:
    > `"내가 이해한 게 맞는지 반례나 빈틈 봐줘: ..."`
  - 이때 헷갈린 지점이 드러나면 세션 마무리 때 해당 개념 노트의 `misconceptions`에 기록해 다음 복습 때 집중 보강한다.

---

### Case 3. `labs/`에서 코드를 짜다 막히거나 다 짰을 때

- **환경 준비**: 순수 Python/CPU 실습은 `make setup`으로 충분하며, PyTorch·RTX 5060(8GB VRAM)을 쓰는 시점에 최초 1회 `make setup-gpu`를 실행한다.
- **막혔을 때 내가 할 말**:
  > `"labs/01-foundations/micrograd.py에서 backward()를 짰는데 같은 노드가 두 번 쓰일 때 gradient가 이상해. 정답 코드는 쓰지 말고 원인 힌트만 줘"`
  > *(실행 에러 로그나 실제 출력값을 함께 붙여주면 리뷰 정확도가 크게 올라간다.)*
- **구현·테스트를 마쳤을 때 내가 할 말**:
  > `"Scalar Value autograd 구현하고 PyTorch랑 gradient 비교 통과했어. 코드 리뷰랑 놓친 엣지케이스 봐줘"`
- **AI의 동작**:
  - 요청 없이 완성 코드를 대신 쓰지 않는다.
  - 내가 작성한 파일과 실행 결과를 직접 읽고 버그, shape 불일치, 수치 안정성, 엣지케이스를 짚어준다.

---

### Case 4. 복습 기한이 도래했을 때 (Spaced Repetition)

- **언제**: 세션 시작 시 `uv run learn review-due`에 기한(`next_review <= 오늘`)이 지난 개념이 뜰 때, 또는 `"오늘 복습할 개념 꺼내줘"`라고 요청할 때.
- **정렬 우선순위**: ① 연체 일수 큰 순 → ② `mastery` 낮은 순 → ③ `misconceptions` 많은 순.
- **복습 결과별 간격 및 숙달도 자동 전이 (`src/learning_os/scheduler.py`)**:

| 복습 결과 (`--outcome`) | 다음 복습 간격 | 기본 `mastery` 자동 전이 |
|---|---|---|
| `fail` | **+1일** | `unseen` → `exposed` / `explained`·`solid` → `implemented` (구현 이력 보존) |
| `partial` | **+3일** | `unseen` → `exposed` / `solid` → `explained` / 나머지 유지 |
| `pass` | **3일 → 7일 → 14일 → 30일 → 60일** | `unseen`·`exposed`·`implemented` → `explained` / `explained`에서 다음 간격 ≥ 14일이면 → **`solid`** |

- **Mastery 5단계 의미**:
  - `unseen`: 아직 학습 전인 예정 개념
  - `exposed`: 자료를 읽거나 설명을 들음 (아직 구현·설명 미검증)
  - `implemented`: `labs/`에서 직접 코드를 구현하고 실행 결과를 확인함
  - `explained`: Feynman 설명 또는 디버깅 체크를 자기 말로 통과함
  - `solid`: 14일 이상 간격의 반복 복습을 통과해 장기 기억에 정착됨

---

### Case 5. 오늘 공부를 마칠 때 (`study-wrap`) — 가장 중요한 5분

> 이 5분 루틴을 생략하지 않으면, **다음 세션에서 AI가 이전 내용을 까먹는 문제가 재발하지 않는다.**

- **내가 AI에게 할 말**:
  > `"오늘 학습 마무리하자"` / `"여기까지 하고 진도랑 위키 정리해 줘"`
- **AI가 순서대로 수행하는 일**:
  1. **3분 Feynman / 디버깅 확인**: 오늘 다룬 핵심 개념 1~2개를 내 말로 설명하거나 짧은 질문에 답한다.
  2. **복습·오개념 기록**: 확인된 항목만 `uv run learn record-review <id> --outcome ...`으로 기록한다 (`--confidence`, `--add-misconception`, `--clear-misconception` 활용).
  3. **지식 컴파일**: 새 개념은 `uv run learn new-concept <id>`로 생성하고, 기존 개념 노트에 직관·수식·`lab_refs`를 반영한다.
  4. **상태 덮어쓰기**: [state.yaml](../state.yaml)을 다음에 바로 이어할 단일 `next_action`으로 덮어쓴다 (60줄 상한 엄수).
  5. **월별 로그 요약**: `logs/YYYY-MM.md`에 3~5줄 요약(수행 내용, 확인된 근거, 다음 행동)만 추가한다.
  6. **인덱스 동기화 & 검증**: `uv run learn sync-index`와 `make check`를 실행해 오류 0건을 확인한다.
- **내가 마지막에 할 일 (Git 커밋)**:
  ```bash
  git status
  git add -A && git commit -m "study: complete scalar Value autograd and verify with PyTorch"
  ```

---

### Case 6. 모듈 완료 · 막힘 보강 · 난이도/범위 조정 (`curriculum-adapt`)

아래 상황에서는 AI에게 **"커리큘럼 조정하자"**라고 말한다.

- **모듈 완료 후 다음 모듈 개방**:
  > `"p1-m1-autograd의 DoD를 모두 마쳤어. completed로 바꾸고 p1-m2-makemore-mlp로 넘어가자"`
- **선수 지식 부족으로 중간 보강이 필요할 때**:
  > `"makemore 역전파가 계속 막혀서 matrix-calculus 개념을 선수 노트로 추가하고 2일 보강하고 싶어"`
- **하드웨어(RTX 5060 8GB VRAM) 또는 일정 변동 반영**:
  > `"8GB VRAM에서 Raschka 5장 실험이 OOM 나서 미니 배치·gradient accumulation 범위로 조정해 줘"`
  > `"이번 달은 주 10시간으로 줄여서 페이스를 현실적으로 조정하자"`

AI는 [curriculum/plan.yaml](../curriculum/plan.yaml)의 4단계 뼈대와 고유 ID·선수 DAG 무결성을 유지하면서 모듈 상태와 [state.yaml](../state.yaml)을 동기화하고 `make check`로 검증한다.

---

### Case 7. 위키 점검 · Obsidian 편집 후 오류 복구 (`wiki-lint`)

- **언제**: 주 1회 정기 위키 정리, 또는 Obsidian/에디터에서 노트를 직접 편집한 뒤 `make check`가 실패했을 때.
- **내가 AI에게 할 말**:
  > `"위키 린트 돌려줘"` / `"make check 오류 확인하고 정리해 줘"`
- **점검·복구 범위**:
  - `wiki/index.md` 불일치 복구 (`uv run learn sync-index`)
  - YAML frontmatter 스키마·파일명(`id`)·카테고리 폴더 일치 점검
  - 깨진 상대 링크·헤딩 앵커·실수로 입력한 `[[wikilink]]` 수정
  - 선수 개념 누락·DAG 순환 탐지 및 공개 안전성 점검

---

### Case 8. 공개 저장소 안전 경계 & 공식 과제 / Obsidian 병행

- **절대 커밋 금지 (`.gitignore` + `learn validate` 이중 차단)**:
  - `.env`, `.env.*` (`.env.example` 제외), API 키/토큰 문자열
  - 모델 가중치 및 체크포인트 (`*.pt`, `*.pth`, `*.safetensors`, `*.bin`, `*.gguf`, `*.ckpt`, `*.onnx`)
  - 5MB 초과 파일 (대용량 데이터셋, PDF 원문 등)
  - 공식 대학 과제의 답안 코드 (예: Stanford CS336)
- **비공개 작업이 필요할 때**:
  - 개인 메모나 비공개 연습 파일은 `.gitignore`에 등록된 `/private/` 아래에 두면 Git과 `learn validate`가 간섭하지 않는다.
  - Stanford CS336 등 외부 공개 제한이 있는 공식 과제는 [공식 과정 정책](../.agents/references/official-course-policies.md)에 따라 **별도 비공개 작업 공간**에서 수행하고, 이 저장소 `wiki/`에는 **자신의 말로 정리한 개념 노트**만 공개 기록한다.
- **Obsidian 볼트로 함께 사용할 때**:
  1. Obsidian에서 `Open folder as vault`로 이 저장소 루트 디렉터리를 연다.
  2. **필수 설정**: `Settings → Files & links → Use [[Wikilinks]]`를 **OFF**로 끈다. (이 설정을 끄면 Obsidian이 자동으로 표준 상대 경로 Markdown 링크 `[제목](concepts/autograd.md)`를 생성해 GitHub 웹 렌더링과 `learn validate`가 100% 호환된다.)
  3. [wiki/index.md](../wiki/index.md)를 Map of Content(MOC)로, Graph View로 개념 간 연결을 탐색한다. (단, `wiki/index.md`는 자동 생성 파일이므로 직접 편집하지 않는다.)

---

## 4. `learn` CLI & `Makefile` 완전 레퍼런스

### `Makefile` 타깃

| 명령 | 동작 |
|---|---|
| `make setup` | 기본 경량 CPU 환경 설치 (`uv sync`, CI와 동일) |
| `make setup-gpu` | 로컬 RTX 5060 GPU 실습 환경 설치 (`uv sync --extra gpu`, PyTorch cu130) |
| `make status` | 현재 학습 상태 대시보드 출력 (`uv run learn status`) |
| `make sync-index` | `wiki/` frontmatter 기반 `wiki/index.md` 재생성 |
| `make validate` | 저장소 전체 결정론적 검증 (`uv run learn validate`) |
| `make lint` / `make typecheck` / `make test` | `ruff` / `mypy` / `pytest` 개별 실행 |
| `make check` | `lint` + `typecheck` + `test` + `validate` 일괄 실행 (Fast/Full Check) |

### `uv run learn` 서브커맨드 치트시트

```bash
# 1) 현재 상태 대시보드 (AI 에이전트용 JSON 출력은 --json 추가)
uv run learn status
uv run learn status --json

# 2) 복습 기한 도래 개념 목록 (특정 기준일 테스트는 --date YYYY-MM-DD)
uv run learn review-due
uv run learn review-due --date 2026-12-20 --json

# 3) 새 위키 개념 노트 스캐폴딩 + wiki/index.md 자동 동기화
uv run learn new-concept scaled-dot-product-attention \
  --title "Scaled Dot-Product Attention" \
  --category concepts \
  --summary "Query-Key inner product scaled by 1/sqrt(d_k) to stabilize softmax gradients." \
  --prerequisite backpropagation \
  --lab-ref labs/02-llm-from-scratch \
  --source "Raschka LLMs from Scratch Ch.3"

# 4) Feynman 복습 결과 기록 + 다음 복습일 자동 계산 + index 동기화
uv run learn record-review autograd \
  --outcome pass \
  --confidence 4 \
  --add-misconception "같은 노드가 여러 분기에서 재사용될 때 grad를 대입(=)이 아니라 누적(+=)해야 함"

# 해결된 오개념 제거 (또는 전부 비우려면 --clear-all-misconceptions)
uv run learn record-review autograd \
  --outcome pass \
  --confidence 5 \
  --clear-misconception "같은 노드가 여러 분기에서 재사용될 때 grad를 대입(=)이 아니라 누적(+=)해야 함"

# 5) 위키 인덱스 강제 재생성
uv run learn sync-index

# 6) 저장소 전체 검증 (JSON 출력은 --json)
uv run learn validate
```

---

## 5. 지식 위키(`wiki/`) 작성 규칙

### 폴더 구분 기준

| 디렉터리 | 무엇을 적는가 | 예시 |
|---|---|---|
| `wiki/concepts/` | 핵심 이론·알고리즘·아키텍처 단위 개념 | `autograd.md`, `bpe-tokenization.md`, `kv-cache.md` |
| `wiki/patterns/` | 반복적으로 쓰는 구현·실험·디버깅·평가 패턴 | `gradient-checking.md`, `vram-budgeting-8gb.md` |
| `wiki/pitfalls/` | 실제로 겪은 치명적 버그·수치 불안정·오개념 정리 | `inplace-residual-autograd-bug.md`, `softmax-overflow.md` |

### YAML Frontmatter 필수 규칙
- `id`: 파일명(확장자 제외)과 **정확히 일치하는 kebab-case** (예: `wiki/concepts/autograd.md` → `id: autograd`)
- `category`: 자신이 속한 폴더명과 일치 (`concepts` | `patterns` | `pitfalls`)
- `summary`: 160자 이하 1줄 요약 (`wiki/index.md` 표에 그대로 표시됨)
- `prerequisites`: `wiki/` 안에 실제로 존재하는 개념 `id` 목록 (순환 참조 불가)
- `lab_refs`: 저장소 루트 기준 실제 존재하는 파일/디렉터리 경로

---

## 6. 4단계 트랙 로드맵 & 주요 공식 원자료

세부 완료 조건(DoD)은 [curriculum/goal.md](../curriculum/goal.md), 모듈별 상태는 [curriculum/plan.yaml](../curriculum/plan.yaml)이 원본이다.

| Phase | 모듈 | 핵심 공식 원자료 | 실습 경로 |
|---|---|---|---|
| **Phase 1: Neural Foundations** | `p1-m1-autograd` → `p1-m2-makemore-mlp` | [Karpathy Zero to Hero](https://karpathy.ai/zero-to-hero.html) (`micrograd`, `makemore`) | [labs/01-foundations/](../labs/01-foundations/README.md) |
| **Phase 2: Modern LLM from Scratch** | `p2-m1-tokenization` → `p2-m2-gpt-architecture` → `p2-m3-pretraining-finetuning` → `p2-m4-modern-architectures` | [karpathy/minbpe](https://github.com/karpathy/minbpe), [rasbt/LLMs-from-scratch](https://github.com/rasbt/LLMs-from-scratch) (Ch.2–7 & Llama 3/Qwen3/MoE Bonus) | `labs/02-llm-from-scratch/` |
| **Phase 3: Training, Post-Training & Reasoning** | `p3-m1-nanochat-pipeline` → `p3-m2-posttraining-eval` → `p3-m3-reasoning-rlvr` | [karpathy/nanochat](https://github.com/karpathy/nanochat), [huggingface/smol-course](https://github.com/huggingface/smol-course) *(VLM Optional)*, [rasbt/reasoning-from-scratch](https://github.com/rasbt/reasoning-from-scratch) (+ Code Verifier) | `labs/03-reasoning-and-scale/` |
| **Phase 4: Systems, Inference & Research** | `p4-m1-cs336-systems-kernels` → `p4-m2-cs336-scaling-data` → `p4-m3-inference-systems` → `p4-m4-paper-reproduction` | [Stanford CS336](https://cs336.stanford.edu/) A2/A3–A4 *(비공개 외부 공간, A1/A5 Optional)*, CS336 Inference·PagedAttention/Speculative Decoding 논문, 타깃 arXiv 논문 | `labs/04-systems-and-research/` |

---

## 7. 자주 발생하는 문제 해결 (Troubleshooting)

| 검증 오류 코드 / 증상 | 원인 | 해결 방법 |
|---|---|---|
| `INDEX_OUT_OF_SYNC` | 위키 노트를 추가·수정했으나 `wiki/index.md`가 구버전임 | `uv run learn sync-index` 실행 |
| `STATE_LINE_LIMIT_EXCEEDED` | `state.yaml`이 60줄을 넘김 | 과거 세션 내용은 `logs/YYYY-MM.md`로 옮기고 `state.yaml`을 현재 상태만 남게 덮어쓰기 |
| `FORBIDDEN_WIKILINK` | 코드 블록 밖에 `[[개념]]` 문법 사용 | 표준 상대 링크 `[개념](concepts/id.md)`로 교체 (Obsidian `Use [[Wikilinks]]` OFF 권장) |
| `BROKEN_LINK` / `BROKEN_ANCHOR` | 없는 파일 경로나 변경된 헤딩 `#앵커`를 가리킴 | 대상 경로·헤딩 확인 후 링크 수정 (`wiki-lint` 스킬 활용) |
| `MISSING_PREREQUISITE` / `PREREQUISITE_CYCLE` | 없는 선수 개념 ID 참조 또는 A→B→A 순환 | 누락 개념을 `uv run learn new-concept`로 생성하거나 순환 간선 제거 |
| `FORBIDDEN_WEIGHT_FILE` / `FORBIDDEN_ENV_FILE` / `FORBIDDEN_SECRET` / `FILE_TOO_LARGE` | 가중치(`*.pt` 등), `.env`, 시크릿 패턴, 5MB 초과 파일이 Git 추적 대상에 포함됨 | 즉시 파일 삭제 또는 `/private/`로 이동하고, 이미 스테이징됐다면 `git rm --cached`로 추적 해제 |
| 이전(v1) 학습 기록·코드가 필요할 때 | 리셋 전 구 허브·노트북·Zoomcamp/Raschka 이력을 다시 보고 싶음 | [archive/README.md](../archive/README.md) 안내에 따라 Git 태그 `archive/v1-before-os-reset`에서 열람 |
