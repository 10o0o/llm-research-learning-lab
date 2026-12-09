---
name: curriculum-adapt
description: 학습자의 막힘, 일정 변화, 하드웨어 제약(8GB VRAM), 모듈 완료에 맞춰 curriculum/plan.yaml과 state.yaml을 안전하게 조정한다. 커리큘럼 조정, 모듈 전환, 난이도/범위 변경 요청 시 사용한다.
---

# Curriculum Adapt

LLM 코어·리서치 단일 트랙의 정체성을 유지하면서 현실적인 학습 속도와 모듈 상태를 조정한다.

## 절차

1. [profile.yaml](../../../profile.yaml), [state.yaml](../../../state.yaml), [curriculum/goal.md](../../../curriculum/goal.md), [curriculum/plan.yaml](../../../curriculum/plan.yaml)을 읽는다.
2. 조정 사유(모듈 DoD 완료, 선수 개념 보강 필요, 8GB VRAM 제약 대응, 학습 시간 변동 등)를 1~2문장으로 명확히 확인한다.
3. 변경 원칙:
   - `curriculum/plan.yaml`의 4단계 큰 뼈대와 고유 ID 규칙을 유지한다.
   - 모듈을 `completed`로 바꿀 때는 `definition_of_done` 근거가 실제로 확인되었는지 점검한다.
   - 새 개념 노트가 필요하면 `uv run learn new-concept <id>`로 추가하고, 선수 지식 DAG에 순환이 생기지 않게 한다.
   - 공식 과제가 포함된 모듈은 [official-course-policies.md](../../references/official-course-policies.md)의 공개/AI 정책을 위반하지 않도록 범위를 유지한다.
4. 변경 후 [state.yaml](../../../state.yaml)의 `active_phase`, `active_module`, `active_lab`, `next_action`을 동기화한다.
5. `make check`를 실행해 `curriculum/plan.yaml` 스키마, 상태 교차 참조, 선수 DAG 무결성이 통과하는지 확인한다.
