---
name: study-start
description: 세션 시작 시 현재 학습 상태, 복습 예정 개념, 오늘의 단일 다음 행동을 로드하고 실습 흐름을 안내한다. 학습 시작, 이어서 공부, 오늘 뭐 할지 물을 때 사용한다.
---

# Study Start

세션을 빠르게 재개하고 불필요한 컨텍스트 로딩을 막기 위한 시작 절차다.

## 절차

1. 터미널에서 `uv run learn status`를 실행해 현재 활성 단계·모듈·다음 행동·기한 도래 복습 항목을 확인한다.
2. [profile.yaml](../../../profile.yaml), [state.yaml](../../../state.yaml), [wiki/index.md](../../../wiki/index.md)만 읽는다. `logs/`는 사용자가 과거 회고를 요청하지 않는 한 기본적으로 읽지 않는다.
3. 기한이 도래한 복습(`uv run learn review-due`)이 있으면 1~2개 개념에 대해 짧은 Feynman 확인 질문을 먼저 제안한다.
4. 현재 활성 모듈(`state.yaml`의 `active_module`)의 개념 노트와 `active_lab` 안내를 확인하고, 오늘의 단일 작업 목표(`next_action`)를 3~5줄로 간결히 제시한다.
5. 공식 과제(예: Stanford CS336)에 착수하거나 재개할 때는 [official-course-policies.md](../../references/official-course-policies.md)를 먼저 확인한다.

## 튜터 가드레일

- 개념 설명은 직관·수식·작은 예시·tensor shape를 포함해 충분히 제공한다.
- 핵심 실습 코드 구현, 실행, 결과의 첫 해석은 학습자가 직접 수행하도록 기다린다.
