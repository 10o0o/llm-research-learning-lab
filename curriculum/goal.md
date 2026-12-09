# LLM Core & Research Engineer — Track Goal & Milestones

이 문서는 Personal LLM Learning OS의 단일 트랙(**LLM Core & Research Engineer**) 목표,
4단계 마일스톤 완료 기준(Definition of Done), 그리고 공개 저장소 학술 정책을 정의한다.

구체적인 모듈 구성과 상태는 [curriculum/plan.yaml](plan.yaml),
학습자 설정과 로컬 장비 제약은 [profile.yaml](../profile.yaml)을 따른다.

## 4-Phase Milestone Definition of Done

### Phase 1 — Neural Foundations (`phase-1-foundations`)
- **Primary Sources**: Karpathy `micrograd`, `makemore`
- **Milestone DoD**:
  - 스칼라 자동미분 엔진(`Value`, topological sort, backward pass)을 직접 구현하고 PyTorch autograd와 수치 그래디언트를 일치 검증한다.
  - 문자 단위 언어 모델(Bigram -> MLP -> BatchNorm/Activations -> WaveNet)을 구현하고, 수동 역전파(manual backprop)와 cross-entropy loss의 수치 안정성(log-sum-exp)을 설명·검증할 수 있다.

### Phase 2 — LLM Architecture & Pretraining from Scratch (`phase-2-llm-from-scratch`)
- **Primary Sources**: Karpathy `minbpe`, Sebastian Raschka *Build a Large Language Model (From Scratch)* Ch.2–7
- **Milestone DoD**:
  - Byte-level BPE 토크나이저를 처음부터 구현하고 encode/decode 왕복 무손실을 검증한다.
  - Causal multi-head self-attention과 GPT-style decoder-only Transformer를 직접 구현하여 소규모 코퍼스 사전학습, 분류/지시 파인튜닝, 텍스트 생성(temperature/top-k)을 RTX 5060 8GB VRAM 환경에서 완주한다.

### Phase 3 — Reasoning Models & End-to-End Training (`phase-3-reasoning-and-scale`)
- **Primary Sources**: Sebastian Raschka *Build a Reasoning Model (From Scratch)*, Karpathy `nanochat`
- **Milestone DoD**:
  - 추론 모델의 inference-time scaling, verifier 기반 평가, RLVR(예: GRPO 계열) 핵심 루프를 작은 스케일에서 구현·비교한다.
  - End-to-end 미니 챗 LLM 파이프라인(pretraining -> SFT -> evaluation)의 전체 데이터 흐름과 메모리·연산 병목을 정량적으로 분석한다.

### Phase 4 — LLM Systems, Post-Training & Paper Reproduction (`phase-4-systems-and-research`)
- **Primary Sources**: Stanford CS336, Hugging Face `smol-course`, selected arXiv LLM paper
- **Milestone DoD**:
  - Stanford CS336 공식 과제는 외부 비공개 작업 공간에서 공식 정책을 준수해 수행하고, 핵심 시스템 개념(메모리 회계, 정밀도, 커널/병렬화 원리)을 자기 언어로 위키에 정리한다.
  - `smol-course` 기반 post-training/정렬·평가 파이프라인을 수행하고, 선정한 최신 LLM 논문 1편의 핵심 메커니즘을 재현 및 ablation study로 검증한다.

## Public-Repo & Academic Integrity Policy

- 이 저장소는 **공개 저장소(`public_repo: true`)** 다.
- **절대 커밋 금지**: 시크릿/API 키, `.env`, 모델 가중치(`*.pt`, `*.safetensors`, `*.gguf` 등), 비공개 데이터, 공식 대학 과제의 답안 코드 및 제출물.
- **공식 과정 정책**: Stanford CS336 등 외부 공식 과제의 AI 사용 및 공개 제한은
  [공식 과정 정책](../.agents/references/official-course-policies.md)을 우선 적용한다.
- **역할 분리**: AI는 개념·수식·shape 설명과 리뷰를 돕고, 핵심 코드 구현·실행·첫 해석은 학습자가 직접 수행한다.
