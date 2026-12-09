# Labs Workspace

이 디렉터리는 Personal LLM Learning OS의 단계별 실습 코드를 두는 공간이다.
모든 핵심 구현, 실행, 첫 결과 해석은 학습자가 직접 수행한다.

## Directory Layout

- [01-foundations/](01-foundations/README.md) — Phase 1: `micrograd`, `makemore` (autograd, manual backprop, character-level LMs)
- `02-llm-from-scratch/` — Phase 2: `minbpe`, Raschka Ch.2–7 & Bonus (BPE, GPT pretraining/finetuning, Llama 3/Qwen3/MoE 현대 아키텍처)
- `03-reasoning-and-scale/` — Phase 3: `nanochat`, `smol-course` *(VLM Optional)*, Raschka Reasoning (mini chat pipeline, SFT/DPO/QLoRA/Eval, GRPO/RLVR + Code Verifier)
- `04-systems-and-research/` — Phase 4: Inference Systems(Roofline·KV Cache·Quantization·Speculative Decoding), paper reproduction (Stanford CS336 A2/A3–A4 공식 과제는 외부 비공개 공간에서 수행)

## Environment & Public Safety Rules

- 기본 경량 개발 환경: `make setup` (`uv sync`)
- 로컬 GPU(RTX 5060 8GB VRAM) 실습 환경: `make setup-gpu` (`uv sync --extra gpu`)
- 모델 체크포인트/가중치(`*.pt`, `*.safetensors`, `*.gguf` 등), 대용량 데이터셋(> 5 MB), 시크릿, 공식 과제 답안은 커밋하지 않는다.
- 공식 과정 정책은 [official-course-policies.md](../.agents/references/official-course-policies.md)를 따른다.
