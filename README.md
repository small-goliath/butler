# Butler

Butler는 Google Drive, Redmine, GitLab을 통합하여 프로젝트 관련 질의응답을 지원하는 AI 기반 도구입니다. 사용자는 자연어로 질문하면 관련 문서, 이슈, 커밋 히스토리를 찾아 답변을 제공받을 수 있습니다.

## ✨ 주요 기능

- 🔐 **Google OAuth 2.0 인증** - 설정한 계정으로만 접근 가능
- 📁 **Google Drive 통합** - 로그인 시 Drive API 권한 자동 획득
- 🎯 **Redmine 통합** - 이슈 조회 및 생성, 파일 업로드/다운로드
- 🦊 **GitLab 통합** - 커밋 히스토리, 브랜치, 태그, 컨트리뷰터 조회 (읽기 전용)
- 🤖 **다중 LLM 프로바이더 지원** - Ollama, Claude, OpenAI, Gemini 선택 가능
- 📤 **파일 업로드 지원** - 질문과 함께 파일 첨부 가능
- 🔄 **실시간 스트리밍 응답** - SSE를 통한 실시간 AI 사고 과정 표시
- 🔧 **MCP (Model Context Protocol)** - HTTP/SSE 기반 외부 서비스 통합

## 🏗️ 시스템 아키텍처

![System Architecture](./diagram/updated_architecture.png)

*PlantUML 소스: [updated_architecture.puml](./diagram/updated_architecture.puml)*

## 📊 시퀀스 다이어그램

![Sequence Diagram](./diagram/updated_sequence.png)

*PlantUML 소스: [updated_sequence.puml](./diagram/updated_sequence.puml)*

## 🚀 CI/CD 파이프라인

![CI/CD Pipeline](./diagram/ci_cd_pipeline.png)

*PlantUML 소스: [ci_cd_pipeline.puml](./diagram/ci_cd_pipeline.puml)*

## 🛠️ 기술 스택

### Frontend
- **React 18** with TypeScript
- **Vite** for development and build
- **Axios** for HTTP requests
- **React Markdown** for message rendering
- **Bootstrap** for UI styling
- **React Feather** for icons

### Backend
- **FastAPI** with async support & SSE streaming
- **LangChain** for LLM orchestration
- **다중 LLM 프로바이더**:
  - **Ollama** - 로컬 LLM (기본값)
  - **Claude** - Anthropic API
  - **OpenAI** - GPT 모델
  - **Gemini** - Google Generative AI
- **Google OAuth 2.0** for authentication
- **MCP (Model Context Protocol)** - HTTP/SSE 기반 서비스 통합
- **Pydantic** for data validation & dynamic schema generation

### MCP Servers
- **Redmine MCP Server** - FastAPI HTTP 서버로 Redmine API 통합
- **Google Drive MCP Server** - FastAPI HTTP 서버로 Drive API 통합
- **GitLab MCP Server** - FastAPI HTTP 서버로 GitLab API 통합 (읽기 전용)

### External Services
- **Google Drive API** - Document access and search
- **Redmine API** - Issue management
- **GitLab API** - Commit history and repository information (read-only)
- **LLM Providers** - Ollama/Claude/OpenAI/Gemini

## 📋 사전 요구사항

### 시스템 요구사항
- Python 3.13+
- Node.js 18+
- Docker & Docker Compose
- LLM 프로바이더 (하나 이상):
  - **Ollama Server** (로컬) - 예: gpt-oss:20b 모델
  - **Claude API Key** (Anthropic)
  - **OpenAI API Key**
  - **Google Gemini API Key**

### Google Cloud Console 설정
1. Google Cloud Console에서 프로젝트 생성
2. OAuth 2.0 클라이언트 ID 생성:
   - 애플리케이션 유형: 웹 애플리케이션
   - 승인된 리디렉션 URI: `http://localhost:5173/oauth/callback`
3. Drive API 활성화

## 🚀 설치 및 실행

### 방법 1: Docker Compose (권장)

#### 1. 저장소 클론
```bash
git clone <repository-url>
cd butler
```

#### 2. 환경변수 설정
`docker/.env` 파일 생성:
```env
# Core Settings
PROJECT_NAME=Butler
LOGGER_CONFIG_PATH=backend/logging_config.yaml

# Port Settings
BACKEND_PORT=8000
FRONTEND_PORT=5173

# CORS
FRONTEND_HOST=http://localhost:5173
BACKEND_CORS_ORIGINS=http://localhost:5173

# LLM Settings (프로바이더 선택)
LLM_PROVIDER=ollama              # ollama, claude, openai, gemini 중 선택
LLM_MODEL=gpt-oss:20b            # 선택한 프로바이더에 맞는 모델명
LLM_TEMPERATURE=0.1
LLM_HOST=http://10.32.3.155:11434  # Ollama 사용 시 필요

# LLM API Keys (해당 프로바이더 사용 시 필요)
# ANTHROPIC_API_KEY=your-claude-api-key
# OPENAI_API_KEY=your-openai-api-key
# GOOGLE_API_KEY=your-gemini-api-key

# MCP Settings
REDMINE_HOST=https://your.redmine.hosst.com/
GITLAB_HOST=https://your.gitlab.hosst.com/

# Google OAuth
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:5173/oauth/callback

# Security
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Frontend Environment
VITE_BACKEND_HOST=http://localhost:8000
```

#### 3. 프론트엔드 빌드
```bash
cd frontend
npm install
npm run build
cd ..
```

#### 4. Docker Compose 실행
```bash
cd docker
docker-compose up --build
```

이제 다음 주소에서 접근 가능합니다:
- 프론트엔드: http://localhost:5173
- 백엔드 API: http://localhost:8000

### 방법 2: 개별 실행 (개발용)

#### 1. 저장소 클론
```bash
git clone https://github.com/small-goliath/butler.git
cd butler
```

#### 2. 환경변수 설정
`.config/.env` 파일 생성 (위의 Docker Compose 환경변수와 동일)

#### 3. MCP 서버 실행 (Docker)
```bash
# Google Drive MCP 서버 실행
cd mcp/mcp-google-drive
docker build -t mcp-google-drive .
docker run -d -p 8001:8001 --name mcp-google-drive mcp-google-drive

# Redmine MCP 서버 실행
cd ../mcp-redmine
docker build -t mcp-redmine .
docker run -d -p 8002:8002 --name mcp-redmine mcp-redmine

# GitLab MCP 서버 실행
cd ../mcp-gitlab
docker build -t mcp-gitlab .
docker run -d -p 8003:8003 --name mcp-gitlab mcp-gitlab
```

**참고**: MCP 서버들은 HTTP/SSE 기반으로 FastAPI로 구현되어 있으며, Docker 컨테이너 관리가 아닌 HTTP 통신을 통해 백엔드와 연결됩니다.

### 방법 3: AWS 배포 (Terraform)

#### 1. AWS 환경 설정
```bash
# AWS CLI 설정
aws configure

# Terraform 설치 (Homebrew)
brew install terraform
```

#### 2. Google OAuth 설정
Google Cloud Console에서:
1. OAuth 2.0 클라이언트 ID 생성
2. 리디렉션 URI: `http://[ALB_DNS_NAME]/oauth/callback`
3. Drive API 활성화

#### 3. Terraform 변수 설정
```bash
cd infra
cp terraform.tfvars.sample terraform.tfvars

# terraform.tfvars 파일 편집
# google_client_id, google_client_secret, jwt_secret_key 설정
```

#### 4. AWS 리소스 배포
```bash
# Terraform 초기화
terraform init

# 배포 계획 확인
terraform plan

# 인프라 배포
terraform apply
```

#### 5. CI/CD 배포
**참고**: Docker 이미지 빌드/푸시는 GitLab CI에서 자동으로 처리되며, 이 스크립트는 ECS 서비스 업데이트만 담당합니다.
실제 deploy는 Jenkins Pipeline을 통해 실행됩니다.
배포된 서비스는 ALB DNS 이름으로 접근 가능합니다.

#### 4. 백엔드 실행
```bash
cd backend
python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 5. 프론트엔드 실행 (새 터미널)
```bash
cd frontend
npm install
npm run dev
```

## 💻 사용법

### 로그인
1. `http://localhost:5173`에 접속
2. "Google로 로그인" 버튼 클릭
3. 지정한 계정으로 인증

### 설정
1. 우측 상단 톱니바퀴 아이콘 클릭
2. API 키 입력 (선택사항)
   - **Redmine API 키**: Redmine → 내 계정 → API 액세스 키에서 확인
   - **GitLab Token**: GitLab → Settings → Access Tokens (read_api 권한 필요)

### 질의응답
자연어로 질문하면 AI가 관련 문서, 이슈, 커밋 히스토리를 찾아 답변합니다. 필요시 파일을 첨부할 수도 있습니다.

**예시 질문들:**
- "구글드라이브에서 웹개발1팀의 2025년 3분기 회식 정보를 찾아줘"
- "구글드라이브에서 최근 배포된 업데이트 내역을 알려줘"
- "레드마인에서 나에게 할당된 일감을 리스트업해줘"
- "GitLab butler 프로젝트의 최근 커밋 히스토리를 보여줘"
- "GitLab에서 main 브랜치의 최근 10개 커밋 메시지를 분석해줘"
- "이 파일을 레드마인 이슈 #1234에 첨부해줘" (파일 첨부)

**실시간 스트리밍**: AI의 사고 과정과 최종 답변이 실시간으로 표시됩니다.

## 🔧 주요 API 엔드포인트

### Authentication
- `POST /api/auth/google-oauth-url` - Google OAuth URL 생성
- `POST /api/auth/google-callback` - OAuth 콜백 처리

### Chat & Query
- `POST /api/query` - 질의응답 요청 (레거시: 스트리밍x)
- `POST /api/query-stream` - 스트리밍 질의응답 요청 (SSE)
  - 지원: `multipart/form-data` (텍스트 질문 + 파일 첨부)
  - 응답: Server-Sent Events (실시간 스트리밍)

### Settings
- `POST /api/redmine-api-key` - Redmine API 키 저장
- `POST /api/gitlab-token` - GitLab Personal Access Token 저장

### MCP Servers
- **Redmine MCP**: `http://localhost:8081`
  - `POST /tools/list` - 사용 가능한 도구 목록
  - `POST /tools/call` - 도구 실행
- **Google Drive MCP**: `http://localhost:8082`
  - `POST /tools/list` - 사용 가능한 도구 목록
  - `POST /tools/call` - 도구 실행
- **GitLab MCP**: `http://localhost:8083`
  - `POST /tools/list` - 사용 가능한 도구 목록
  - `POST /tools/call` - 도구 실행

### Health Check
- `GET /` - 기본 상태 확인
- `GET /health` - 헬스 체크

## 📁 프로젝트 구조

```
butler/
├── backend/                 # FastAPI 백엔드
│   ├── app/
│   │   ├── main.py         # FastAPI 앱 및 라우터
│   │   ├── auth.py         # 인증 로직
│   │   ├── service.py      # Agent 서비스
│   │   ├── schemas.py      # Pydantic 모델
│   │   ├── config.py       # 설정 관리
│   │   └── user_data_manager.py  # 사용자 데이터 관리
│   └── requirements.txt
├── frontend/               # React 프론트엔드
│   ├── src/
│   │   ├── App.tsx        # 메인 앱 컴포넌트
│   │   ├── components/    # UI 컴포넌트들
│   │   └── main.tsx       # 앱 진입점
│   ├── package.json
│   └── vite.config.ts
├── mcp/                   # MCP 서버들
│   ├── mcp-google-drive/  # Google Drive MCP
│   ├── mcp-redmine/       # Redmine MCP
│   └── mcp-gitlab/        # GitLab MCP (읽기 전용)
└── .config/
    └── .env              # 환경변수 설정
```

## 🔒 보안 고려사항

- **도메인 제한**: 지정한 계정만 접근 가능
- **토큰 암호화**: 사용자 인증 정보는 암호화되어 저장
- **CORS 설정**: 허용된 Origin에서만 요청 가능
- **JWT 토큰**: 24시간 만료되는 액세스 토큰 사용

## 🐛 문제 해결

### 자주 발생하는 문제들

1. **로그인 실패 (`redirect_uri_mismatch`)**
   ```
   해결: Google Cloud Console에서 리디렉션 URI 확인
   설정값: http://localhost:5173/oauth/callback
   ```

2. **LLM 연결 실패**
   ```
   해결: 선택한 LLM 프로바이더 설정 확인
   - Ollama: LLM_HOST 환경변수 확인 (예: http://10.32.3.155:11434)
   - Claude: ANTHROPIC_API_KEY 확인
   - OpenAI: OPENAI_API_KEY 확인
   - Gemini: GOOGLE_API_KEY 확인
   ```

3. **MCP 서버 연결 실패**
   ```
   해결: MCP 서버가 실행 중인지 확인
   docker ps | grep mcp

   포트 확인:
   - Redmine MCP: localhost:8002
   - Google Drive MCP: localhost:8001
   ```

4. **파일 업로드 실패**
   ```
   해결: 공유 볼륨 설정 확인
   - Docker Compose 사용 시 /tmp/shared 볼륨이 마운트되어 있는지 확인
   - 파일 크기 제한 확인 (기본: 10MB)
   ```

5. **Agent 최대 반복 횟수 도달**
   ```
   해결: 더 구체적인 질문으로 다시 시도
   예: "전체 문서" → "특정 팀의 특정 기간 문서"
   ```

6. **스트리밍 응답이 표시되지 않음**
   ```
   해결:
   - 브라우저 콘솔에서 SSE 연결 상태 확인
   - CORS 설정 확인 (BACKEND_CORS_ORIGINS)
   - /api/query-stream 엔드포인트 사용 확인
   ```

## 📞 지원

문제가 발생하거나 질문이 있으시면 이슈를 생성해주세요.