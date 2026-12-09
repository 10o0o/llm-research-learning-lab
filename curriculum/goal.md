# LLM Core & Research Engineer — Track Goal & Milestones

이 문서는 Personal LLM Learning OS의 단일 트랙(**LLM Core & Research Engineer**) 목표,
9~12개월(주 12시간 기준) 4단계 마일스톤 완료 기준(Definition of Done),
2-Tier 연산 자원 전략, 그리고 공개 저장소 학술 정책을 정의한다.

구체적인 모듈 구성·개념 로드맵·상태는 [curriculum/plan.yaml](plan.yaml),
학습자 설정과 로컬 장비 제약은 [profile.yaml](../profile.yaml)을 따른다.

## Track Scope & 2-Tier Compute Strategy

- **트랙 범위**: Text LLM Core(아키텍처·사전학습) + Post-Training/Reasoning(SFT·DPO·GRPO·실행 기반 Code/Tool Verifier) + Systems/Inference에 90% 집중한다.
  - **VLM(Multimodal)**은 Phase 3 `smol-course` 내 선택(Optional) 모듈로 분리한다.
  - **Stanford CS336 A1/A5**는 Phase 2~3과 중복도가 높으므로 선택(Optional)으로 두고, 핵심 에너지를 **A2(Systems/Kernels)**와 **A3–A4(Scaling Laws/Data)**에 집중한다.
- **2-Tier 연산 자원 전략**:
  - **Tier 1 — 로컬 RTX 5060 Laptop (8GB VRAM, 학습 시간의 ~90%)**: 모든 코드 구현, 유닛 테스트, gradient check, 소규모(≤0.6B LoRA/QLoRA 또는 ≤50M from-scratch) 학습·추론·프로파일링을 수행한다.
  - **Tier 2 — 선택적 단기 스팟 클라우드 GPU (총 \$30–\$80 수준, 선택 사항)**: `nanochat` 미니 완주, CS336 멀티 GPU(DDP/FSDP) 벤치마크, 최종 논문 재현 확인 실험에만 필요시 단기 투입한다. 클라우드를 사용하지 않을 경우 각 모듈의 **로컬 8GB 대체 DoD**로 완주하며, 단일 GPU 실험을 멀티 GPU 검증으로 기록하지 않는다.

## 4-Phase Milestone Definition of Done

### Phase 1 — Neural Foundations (`phase-1-foundations`, ~5–6주)
- **Primary Sources**: Karpathy `micrograd`, `makemore`
- **Milestone DoD**:
  - 스칼라 자동미분 엔진(`Value`, topological sort, backward pass)을 직접 구현하고 PyTorch autograd와 수치 그래디언트를 일치 검증한다.
  - 문자 단위 언어 모델(Bigram → MLP → BatchNorm/Activations → WaveNet)을 구현하고, 수동 역전파(manual backprop), cross-entropy loss의 수치 안정성(log-sum-exp), 그리고 자기회귀 LLM이 BatchNorm 대신 LayerNorm/RMSNorm을 쓰는 이유를 설명·검증할 수 있다.

### Phase 2 — Modern LLM Architecture & Pretraining from Scratch (`phase-2-llm-from-scratch`, ~8–10주)
- **Primary Sources**: Karpathy `minbpe`, Sebastian Raschka *Build a Large Language Model (From Scratch)* Ch.2–7 및 Bonus (Llama 3 / Qwen3 Dense & MoE), DeepSeek MLA & Hybrid Attention 참고 자료
- **Milestone DoD**:
  - Byte-level BPE 토크나이저를 처음부터 구현하고 UTF-8 왕복 무손실과 텍스트/코드 압축률을 검증한다.
  - Causal multi-head self-attention과 GPT-style decoder-only Transformer를 직접 구현하여 소규모 코퍼스 사전학습, 디코딩 전략(temperature/top-k/top-p), 분류/지시 파인튜닝을 RTX 5060 8GB VRAM에서 완주한다.
  - GPT 블록을 현대 표준 아키텍처(**Pre-RMSNorm, RoPE, SwiGLU, GQA, QK-Norm**)와 최소 **Sparse MoE** 라우터(load-balancing 확인 포함)로 업그레이드 구현하고, **MLA** 및 **Hybrid/Linear Attention** 트레이드오프를 위키에 정리한다.

### Phase 3 — End-to-End Training, Post-Training & Reasoning (`phase-3-reasoning-and-scale`, ~9–12주)
- **Primary Sources**: Karpathy `nanochat`, Hugging Face `smol-course` *(VLM Optional)*, Sebastian Raschka *Build a Reasoning Model (From Scratch)* + 실행 기반 Code/Tool Verifier 확장
- **Milestone DoD**:
  - **End-to-End Pipeline (`nanochat`)**: Pretraining → SFT → Eval 전체 흐름(RoPE, Muon/AdamW, WSD 스케줄, VRAM·처리량 회계)을 해부하고, 로컬 8GB VRAM에서 축소 toy scale 실행을 재현한다(선택: 단기 클라우드 스팟으로 미니 챗 체크포인트 완주).
  - **Post-Training & Eval (`smol-course`)**: ≤0.6B 오픈 모델에서 LoRA/QLoRA 기반 SFT, 선호 정렬(DPO/ORPO), 소규모 Synthetic Data 생성·큐레이션, 재현 가능한 평가 및 데이터 오염/LLM-as-a-Judge 편향 점검을 로컬 8GB VRAM에서 완주한다(VLM은 Optional).
  - **Reasoning & RLVR (Raschka Reasoning)**: KV-cached 생성, inference-time scaling(Best-of-N, self-consistency, self-refinement), 8GB VRAM 최적화(LoRA + gradient checkpointing + reference offload) 기반 from-scratch **GRPO** 루프를 **수학 Verifier + 샌드박스 Python/Tool 실행 Verifier 1개**로 구현·비교하고, 소규모 Reasoning Distillation을 수행한다.

### Phase 4 — LLM Systems, Inference & Research (`phase-4-systems-and-research`, ~12–16주)
- **Primary Sources**: Stanford CS336 (A2 Systems, A3 Scaling Laws, A4 Data; *A1/A5 Optional*), CS336 Inference 강의 + PagedAttention/Speculative Decoding/Quantization 논문, 선정 최신 arXiv LLM 논문 1편
- **Milestone DoD**:
  - **Systems & Kernels (CS336 A2)**: 외부 비공개 작업 공간에서 공식 정책을 준수해 메모리/FLOPs 회계, Roofline 분석, BF16/FP8 혼합 정밀도, FlashAttention/Triton 커널 실습을 수행하고(단일 GPU 로컬 프로파일링 + 선택적 단기 멀티 GPU 클라우드로 DDP/FSDP 검증), 자기 언어로 위키 노트를 정리한다.
  - **Scaling Laws & Data (CS336 A3–A4)**: 외부 비공개 작업 공간에서 empirical scaling law 피팅과 웹 데이터 필터링·MinHash/LSH 중복 제거 파이프라인을 수행하고, Scaling Laws, $\mu$P, Mid-training/Annealing 데이터 전략을 위키에 정리한다.
  - **Inference & Serving Systems**: 8GB VRAM에서 Prefill(compute-bound) vs Decode(memory-bandwidth-bound) Roofline을 실측하고, KV Cache·Quantization(INT8/INT4) 메모리 비교 및 최소 Speculative Decoding 프로토타입을 구현하며, PagedAttention과 Continuous Batching 원리를 위키에 정리한다.
  - **Paper Reproduction & Ablation**: 선정한 최신 LLM 논문 1편의 핵심 알고리즘 또는 시스템 주장을 통제된 ablation study로 재현하고(로컬 8GB 축소 실험 + 선택적 단기 클라우드 확인 실험), 간결한 기술 리포트로 마무리한다.

## Public-Repo & Academic Integrity Policy

- 이 저장소는 **공개 저장소(`public_repo: true`)** 다.
- **절대 커밋 금지**: 시크릿/API 키, `.env`, 모델 가중치(`*.pt`, `*.safetensors`, `*.gguf` 등), 비공개 데이터, 공식 대학 과제의 답안 코드 및 제출물.
- **공식 과정 정책**: Stanford CS336 등 외부 공식 과제의 AI 사용 및 공개 제한은
  [공식 과정 정책](../.agents/references/official-course-policies.md)을 우선 적용한다.
- **역할 분리**: AI는 개념·수식·shape 설명과 리뷰를 돕고, 핵심 코드 구현·실행·첫 해석은 학습자가 직접 수행한다.
