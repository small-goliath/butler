# dkd-dobberkau 님께 감사드립니다.

## Redmine API 사용을 위한 맞춤 안내

### 유용한 팁
- 이슈를 생성할 때는 항상 프로젝트 ID를 먼저 확인하세요.
- 날짜 매개변수에는 ISO 형식(YYYY-MM-DD)을 사용하세요.
- 상태 ID: 1=신규, 2=진행, 3=해결, 5=닫힘
- 우선순위 ID: 1=낮음, 2=보통, 3=높음, 4=긴급, 5=즉시

### 일반적인 쿼리 매개변수
- offset: 페이지네이션 오프셋 (기본값: 0)
- limit: 반환할 항목 수 (기본값: 25, 최대: 100)
- sort: 정렬 기준 필드 (예: 'id:desc', 'priority:asc')

### 예시 쿼리
- 모든 열린 이슈 가져오기: `/issues.json?status_id=open`
- 높은 우선순위 이슈 가져오기: `/issues.json?priority_id=>=3`
- 텍스트로 이슈 찾기: `/issues.json?subject=~search_term`
- 나에게 할당된 이슈 가져오기: `/issues.json?assigned_to_id=me`

## 자주 사용하는 API 엔드포인트

- `/projects/ops.json` - 프로젝트 상세 정보
- `/projects/ops/memberships.json` - 프로젝트 멤버
- `/projects/ops/issue_categories.json` - 이슈 범주
- `/trackers.json` - 사용 가능한 유형
- `/issues.json?project_id=ops` - Operations 프로젝트의 이슈
- `/issues/{issue_id}.json` - 특정 이슈 상세 정보

### 작업 시간 입력 형식
- hours: 십진수 형태의 시간 (예: 1.5)
- activity_id: 작업 종류 ID
- comments: 작업 내용에 대한 선택적 설명

### 이슈 생성 필드
- project_id: (필수) 프로젝트의 ID 또는 식별자
- subject: (필수) 이슈 제목
- description: 상세 설명, 마크다운 지원
- priority_id: 이슈 우선순위 (1-5)
- assigned_to_id: 이슈를 할당할 사용자 ID
- parent_issue_id: 하위 작업을 위한 상위 이슈 ID
- start_date/due_date: YYYY-MM-DD 형식
- estimated_hours: 예상 소요 시간을 십진수 시간으로 입력