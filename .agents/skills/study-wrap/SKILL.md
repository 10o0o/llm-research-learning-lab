---
name: study-wrap
description: 학습 세션 종료 시 Feynman 복습 기록, 개념 노트 갱신, state.yaml 업데이트, 월별 로그 요약, 저장소 검증을 순서대로 마무리한다. 학습 종료, 세션 정리, 진도 저장 시 사용한다.
---

# Study Wrap

세션에서 실제로 확인된 진도와 이해도만 결정론적으로 기록하고 저장소를 깨끗하게 마감한다.

## 절차

1. 오늘 다룬 개념 중 학습자가 직접 설명·구현·검증한 항목만 `uv run learn record-review <id> --outcome <pass|partial|fail>`로 기록한다.
   - 필요 시 `--confidence <1..5>`, `--add-misconception "..."`, `--clear-misconception "..."` 옵션을 함께 전달한다.
   - 단순 AI 설명 청취나 동의만으로 `pass`를 주지 않는다.
2. 새로 정리할 개념이 있으면 `uv run learn new-concept <id>`로 스캐폴딩하고, 학습자의 이해와 실습 참조(`lab_refs`)를 반영한다.
3. [state.yaml](../../../state.yaml)을 갱신한다:
   - `updated_at`, `active_phase`, `active_module`, `active_lab`, 단일 `next_action`, `blocked_on`, `recent_focus`(최대 5개), `pending_reviews`를 최신 상태로 맞춘다.
   - 반드시 60줄 상한을 지킨다.
4. 현재 월의 로그 파일(`logs/YYYY-MM.md`)에 3~5줄의 짧은 세션 요약(수행 내용, 확인된 근거, 다음 행동)을 추가한다.
5. `uv run learn sync-index`와 `make check`를 실행해 스키마·링크·인덱스·공개 안전성 오류가 0건인지 확인한다.
