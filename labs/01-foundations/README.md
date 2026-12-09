# Phase 1: Neural Foundations Lab

Phase 1의 목표는 자동미분, 역전파, 문자 단위 신경망 언어 모델을 밑바닥부터 직접 구현하고
수치 검증(gradient check)과 학습 진단을 체득하는 것이다.

## Modules & Linked Concepts

1. **`p1-m1-autograd` (Karpathy `micrograd`)**
   - 목표: 스칼라 `Value` 계산 그래프와 topological reverse-mode autograd 구현 및 PyTorch 대비 그래디언트 검증.
   - 관련 개념 노트: [autograd.md](../../wiki/concepts/autograd.md), [backpropagation.md](../../wiki/concepts/backpropagation.md)
2. **`p1-m2-makemore-mlp` (Karpathy `makemore`)**
   - 목표: Bigram -> MLP -> BatchNorm -> WaveNet 구현, 수동 역전파(manual backprop) 검증, 활성화/그래디언트 분포 진단, 그리고 자기회귀 LLM이 BatchNorm 대신 LayerNorm/RMSNorm을 쓰는 이유 정리.
   - 관련 개념 노트: [cross-entropy-loss.md](../../wiki/concepts/cross-entropy-loss.md), [backpropagation.md](../../wiki/concepts/backpropagation.md) *(진입 시 `batchnorm-vs-layernorm` 추가)*

## Working Conventions

- 실습 스크립트와 테스트는 이 디렉터리 아래 모듈별 하위 폴더 또는 독립 파일로 작성한다.
- 데이터셋 원본이나 체크포인트 파일은 커밋하지 않고 `.gitignore` 규칙을 따른다.
- 구현과 실험이 끝나면 핵심 통찰과 오개념(misconception)을 해당 위키 노트에 반영한다.
