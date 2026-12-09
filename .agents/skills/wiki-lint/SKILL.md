---
name: wiki-lint
description: 위키 노트 frontmatter, wiki/index.md 동기화, 로컬 Markdown 링크, 선수 지식 DAG, 공개 저장소 안전성(시크릿·가중치)을 점검하고 복구한다. 위키 점검, 링크 깨짐, 인덱스 불일치, 검증 오류 수정 시 사용한다.
---

# Wiki Lint

위키와 저장소 전체의 구조적 무결성을 결정론적 도구로 점검하고 정리한다.

## 절차

1. `uv run learn validate`를 실행해 현재 오류 목록을 확인한다.
2. 오류 유형별로 수정한다:
   - **인덱스 불일치(`INDEX_OUT_OF_SYNC`)**: `uv run learn sync-index`로 [wiki/index.md](../../../wiki/index.md)를 재생성한다.
   - **frontmatter / 스키마 오류**: `id`(파일명과 일치하는 kebab-case), `summary`(160자 이하), `mastery`, `confidence`(1..5), 날짜 형식, `prerequisites` 참조 존재 여부를 수정한다.
   - **링크 / 앵커 / 위키링크 오류**: `[[wikilink]]`를 표준 상대 경로 Markdown 링크로 교체하고 깨진 경로·헤딩 앵커를 바로잡는다.
   - **공개 안전성 경고**: 추적 중인 `.env`, 시크릿 패턴, 모델 가중치(`*.pt`, `*.safetensors` 등), 5MB 초과 파일이 있으면 즉시 추적에서 제외하거나 제거한다.
3. 필요 시 `uv run learn review-due`로 복습 일정이 누락되었거나 과도하게 밀린 개념이 없는지 확인한다.
4. 마지막으로 `make check`와 `git diff --check`를 실행해 모든 검사가 통과함을 확인한다.
