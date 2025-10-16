# Redmine 환경 안내

이 문서는 향후 이슈 관리 및 API 상호작용에 도움이 될 Redmine 환경 구조에 대한 주요 정보를 담고 있습니다.

## 프로젝트 구조

- **기본 프로젝트**: Operations (ID: 1, 식별자: "ops")
- **프로젝트 상태**: 활성 (상태 ID: 1)
- **프로젝트 공개 여부**: 공개
- **생성일**: 2025년 3월 15일
- **최종 수정일**: 2025년 3월 18일

## 팀 멤버 및 역할

모든 멤버는 관리자(Manager) 역할을 가집니다 (역할 ID: 3):

1. **Alex Wilson** (ID: 5)
2. **Morgan Chen** (ID: 6)
3. **Taylor Roberts** (ID: 7)
4. **Jordan Bailey** (ID: 8)

## 이슈 범주

1. **Task - Technical** (ID: 1)
2. **Task - Advisory** (ID: 2)
3. **Deployment** (ID: 3)
4. **Task - Customer** (ID: 4)
5. **Task - Portal** (ID: 5)
6. **DEV** (ID: 6)

## 사용 가능한 유형 (Trackers)

1. **Code** (ID: 1) - 기본 유형
2. **Feature** (ID: 2)
3. **Support** (ID: 3)

## 이슈 상태

시스템에서 식별된 상태 ID:
1. **신규** (ID: 1, is_closed: true)
2. **진행** (ID: 2)
3. **피드백** (ID: 4)
4. **완료** (ID: 5, is_closed: true)
5. **취소** (ID: 6, is_closed: true)
6. **백로그** (ID: 7, is_closed: true)
7. **파이프라인** (ID: 8)

## 사용자 정의 필드

1. **Pull Request 검토자** (ID: 2, 다중 선택 가능: true)
2. **Pull Request 대상 브랜치** (ID: 3, 다중 선택 가능: true)

## API 사용 참고사항

- 이슈 생성 또는 업데이트 시 기본 유형은 "Code" (ID: 1)입니다.
- Operations 프로젝트의 모든 이슈에는 범주가 할당되어야 합니다.
- 작업 단위(WU)는 단위당 8시간(1일)으로 계산됩니다.
- 예상 시간은 시간 단위로 설정해야 합니다 (WU × 8).
- Redmine에서 `start_date`와 `due_date`의 형식은 "YYYY-MM-DD"입니다.

## Pull Request 통합

이 정보는 유용하지 않으므로 무시해 주세요.

## 자주 사용하는 API 엔드포인트

- `/projects/ops.json` - 프로젝트 상세 정보
- `/projects/ops/memberships.json` - 프로젝트 멤버
- `/projects/ops/issue_categories.json` - 이슈 범주
- `/trackers.json` - 사용 가능한 유형
- `/issues.json?project_id=ops` - Operations 프로젝트의 이슈
- `/issues/{issue_id}.json` - 특정 이슈 상세 정보