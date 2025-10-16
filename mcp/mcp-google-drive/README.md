# MCP Google Drive Server

Google Drive와 MCP (Model Context Protocol)를 통합하는 서버입니다. OAuth 2.0과 서비스 계정 인증을 지원하여 Google Drive의 파일과 폴더에 안전하게 접근할 수 있습니다.

## ✨ 주요 기능

- 📁 **파일 및 폴더 목록 조회** - Drive 파일과 폴더를 검색하고 나열
- 📄 **파일 정보 조회** - 파일 메타데이터 및 상세 정보 확인
- 📥 **파일 다운로드** - Drive 파일을 로컬로 다운로드
- 📤 **파일 업로드** - 로컬 파일을 Drive에 업로드
- 📂 **폴더 생성** - 새로운 폴더 생성 및 관리
- 🔗 **파일 공유** - 특정 사용자에게 파일 접근 권한 부여
- 🗑️ **파일 삭제** - Drive 파일 및 폴더 삭제
- 🔐 **다중 인증 방식** - OAuth 2.0 및 서비스 계정 지원

## 🔒 인증 방식

### 1. OAuth 2.0 액세스 토큰 (권장)
현재 Butler 시스템에서 사용하는 방식입니다. 사용자가 로그인할 때 획득한 액세스 토큰을 직접 사용합니다.

```json
{
  "access_token": "ya29.a0AfH6SMC...",
  "refresh_token": "1//0GWt...",
  "token_uri": "https://oauth2.googleapis.com/token",
  "client_id": "your-client-id",
  "client_secret": "your-client-secret"
}
```

### 2. 서비스 계정 (대용량 처리용)
시스템 간 자동화된 접근이 필요한 경우 사용합니다.

```json
{
  "type": "service_account",
  "project_id": "your-project",
  "private_key_id": "key-id",
  "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n",
  "client_email": "service-account@project.iam.gserviceaccount.com",
  "client_id": "12345678901234567890",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token"
}
```

## 📋 사전 요구사항

- Python 3.10+
- Docker (컨테이너 실행용)
- Google Cloud Console 프로젝트
- Google Drive API 활성화

## 🚀 설치 및 실행

### 방법 1: Docker 실행 (권장)

```bash
# 이미지 빌드
docker build -t mcp-google-drive .

# 컨테이너 실행
docker run -d \
  --name mcp-google-drive \
  -e GOOGLE_CREDENTIALS_JSON='{"access_token":"your-token",...}' \
  -p 8001:8001 \
  mcp-google-drive
```

### 방법 2: 로컬 개발

```bash
# 의존성 설치
pip install uv
uv sync

# 서버 실행
uv run -m mcp_google_drive.server main
```

## 🛠️ 환경 변수

| 변수명 | 설명 | 필수 여부 | 예시 |
|--------|------|----------|------|
| `GOOGLE_CREDENTIALS_JSON` | Google 인증 정보 (JSON 문자열) | ✅ | `'{"access_token":"ya29..."}'` |
| `GOOGLE_CREDENTIALS_FILE` | 인증 파일 경로 (로컬 개발용) | ❌ | `credentials.json` |
| `GOOGLE_TOKEN_FILE` | 토큰 파일 경로 (로컬 개발용) | ❌ | `token.json` |

## 📡 MCP 도구 (Tools)

### 1. list_drive_files
Google Drive 파일과 폴더 목록을 조회합니다.

**파라미터:**
- `folder_id` (선택): 특정 폴더 ID
- `query` (선택): 검색 쿼리 (예: `name contains '회의록'`)
- `page_size` (선택): 결과 개수 제한 (기본값: 10)

**예시 쿼리:**
- `name contains '2024년 계획'` - 파일명에 '2024년 계획' 포함
- `mimeType = 'application/vnd.google-apps.folder'` - 폴더만 검색
- `modifiedTime > '2024-01-01T00:00:00'` - 2024년 이후 수정된 파일

### 2. get_file_info
특정 파일의 상세 정보를 조회합니다.

**파라미터:**
- `file_id` (필수): Google Drive 파일 ID

### 3. download_file
파일을 다운로드합니다.

**파라미터:**
- `file_id` (필수): 다운로드할 파일 ID
- `output_path` (선택): 저장할 파일 경로

### 4. upload_file
로컬 파일을 Google Drive에 업로드합니다.

**파라미터:**
- `file_path` (필수): 업로드할 로컬 파일 경로
- `folder_id` (선택): 업로드할 폴더 ID
- `file_name` (선택): Drive에 저장될 파일명

### 5. create_folder
새 폴더를 생성합니다.

**파라미터:**
- `folder_name` (필수): 폴더명
- `parent_folder_id` (선택): 상위 폴더 ID

### 6. delete_file
파일이나 폴더를 삭제합니다.

**파라미터:**
- `file_id` (필수): 삭제할 파일/폴더 ID

### 7. share_file
파일을 특정 사용자와 공유합니다.

**파라미터:**
- `file_id` (필수): 공유할 파일 ID
- `email` (필수): 공유받을 사용자 이메일
- `role` (선택): 권한 수준 (`reader`, `writer`, `owner`)

## 🔧 사용 예시

### butler 시스템과의 통합
```python
# butler 백엔드에서 MCP Google Drive 서버 호출
tools = [
    {
        "name": "list_drive_files",
        "description": "Google Drive 파일 목록 조회",
        "parameters": {
            "query": "name contains '웹개발1팀' and modifiedTime > '2024-09-01T00:00:00'"
        }
    }
]
```

### 일반적인 질의 예시
- "구글드라이브에서 웹개발1팀의 2025년 3분기 회식 정보를 찾아줘"
- "최근 일주일간 수정된 문서들을 보여줘"
- "프로젝트 관련 폴더를 만들어줘"

## 📁 프로젝트 구조

```
mcp-google-drive/
├── mcp_google_drive/
│   ├── __init__.py
│   └── server.py          # MCP 서버 메인 로직
├── Dockerfile             # Docker 컨테이너 설정
├── pyproject.toml         # Python 패키지 설정
├── docker-build.sh        # Docker 빌드 스크립트
├── Makefile              # 빌드 자동화
└── README.md             # 프로젝트 문서
```

## 🐛 문제 해결

### 자주 발생하는 문제들

1. **인증 실패**
   ```
   오류: 인증 정보가 제공되지 않았습니다
   해결: GOOGLE_CREDENTIALS_JSON 환경변수 확인
   ```

2. **권한 부족 오류**
   ```
   오류: 403 Forbidden
   해결: Google Drive API가 활성화되어 있는지 확인
        OAuth 스코프에 drive 권한이 포함되어 있는지 확인
   ```

3. **파일 찾을 수 없음**
   ```
   오류: 404 File not found
   해결: 파일 ID가 정확한지 확인
        파일이 삭제되지 않았는지 확인
   ```

4. **토큰 만료**
   ```
   오류: 401 Invalid credentials
   해결: 액세스 토큰을 새로 발급받아 교체
   ```

## 🔒 보안 고려사항

- 인증 정보는 환경변수로만 전달하고 로그에 기록하지 않습니다
- Docker 컨테이너는 최소 권한으로 실행됩니다
- 액세스 토큰은 필요한 스코프만 포함하도록 제한됩니다
- 파일 업로드/다운로드 시 경로 검증을 수행합니다

## 📞 지원

문제가 발생하거나 질문이 있으시면 이슈를 생성해주세요.