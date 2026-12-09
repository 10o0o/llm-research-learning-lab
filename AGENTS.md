# Personal LLM Learning OS — Agent Guide

한국어로 돕는다. 이 저장소는 LLM 코어·리서치 단일 트랙을 위한 Personal LLM Learning OS다.

## 핵심 규칙

- **역할 분리**: 개념 설명(직관·수식·shape·예시)은 충분히 제공하고, 핵심 실습 코드 구현과 실행·첫 해석은 학습자가 직접 수행한다.
- **공개 저장소 안전**: 시크릿, `.env`, 모델 가중치(`*.pt`, `*.safetensors` 등), 공식 과제 답안(예: Stanford CS336)은 절대 커밋하지 않는다.
- **공식 과정 정책**: [official-course-policies.md](.agents/references/official-course-policies.md)를 따른다.
- **이력 보존**: 구 학습 허브 문서는 [archive/README.md](archive/README.md)의 Git 태그(`archive/v1-before-os-reset`)에서 복구할 수 있다.

## 검증 명령

- Fast Check: `make check`
- Full Check: `make check`

## 환경 관리

- 기본 경량 CPU 환경: `make setup` (`uv sync`)
- 로컬 RTX 5060 GPU 실습 환경: `make setup-gpu` (`uv sync --extra gpu`)
- `CLAUDE.md -> AGENTS.md` 심볼릭 링크를 유지한다.
