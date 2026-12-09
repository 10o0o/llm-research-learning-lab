# Personal LLM Learning OS

LLM 코어·리서치 단일 트랙(**LLM Core & Research Engineer**)을 위한 Personal LLM Learning OS다.

## 핵심 파일

| 경로 | 역할 |
|---|---|
| [profile.yaml](profile.yaml) | 학습자 North Star, 하드웨어 제약, 튜터 스타일 |
| [state.yaml](state.yaml) | 현재 활성 단계/모듈과 다음 행동 (60줄 상한) |
| [curriculum/goal.md](curriculum/goal.md) · [curriculum/plan.yaml](curriculum/plan.yaml) | 4단계 LLM 코어/리서치 트랙 목표 및 모듈 계획 |
| [wiki/index.md](wiki/index.md) | 자동 동기화되는 개념·패턴·주의점 위키 색인 |
| [labs/README.md](labs/README.md) | 단계별 실습 공간 안내 |
| [logs/README.md](logs/README.md) | 월별 세션 요약 로그 |
| [AGENTS.md](AGENTS.md) | 에이전트 역할과 검증 규칙 |
| [archive/README.md](archive/README.md) | 이전 허브(v1) 복구 안내 |

## 빠른 시작

```bash
make setup
uv run learn status
make check
```
