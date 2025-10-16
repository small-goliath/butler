# MCP Redmine

**상태: 잘 작동하며 알려진 버그 없이 매일 사용 중입니다.**

**상태2: PyPI에 패키지를 추가하고 사용법 안내를 업데이트했습니다. 문제가 있다면 보고해주세요 :)**

Claude를 당신의 Redmine 비서로 만들어보세요! MCP Redmine은 Claude Desktop을 당신의 Redmine 인스턴스에 연결하여 다음을 가능하게 합니다:

- 프로젝트 및 이슈 검색 및 탐색
- 마크다운을 완벽하게 지원하는 이슈 생성 및 업데이트
- 파일 첨부 업로드 및 다운로드
- 작업 시간 관리 및 추적
- 이슈 상태 및 필드 업데이트
- 포괄적인 Redmine API 기능 접근

API 요청에는 httpx를 사용하며, 포괄적인 API 커버리지를 위해 Redmine OpenAPI 사양과 통합됩니다.

![MCP Redmine 작동 모습](https://raw.githubusercontent.com/runekaagaard/mcp-redmine/refs/heads/main/screenshot.png)


## Claude Desktop과 함께 사용하기
### 1. `uv`를 사용한 설치

uv가 설치되어 있는지 확인하세요.
```bash
uv --version
```

아직 설치하지 않았다면 uv를 설치하세요.

- Linux
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

- macOS
  ```zsh
  brew install uv
  ```

- Windows
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

`claude_desktop_config.json`에 다음을 추가하세요:
```json
  {
    "mcpServers": {
      "redmine": {
        "command": "uvx",
        "args": ["--from", "mcp-redmine==2025.09.03.141435", 
                "--refresh-package", "mcp-redmine", "mcp-redmine"],
        "env": {
          "REDMINE_URL": "https://your-redmine-instance.example.com",
          "REDMINE_API_KEY": "your-api-key",
          "REDMINE_REQUEST_INSTRUCTIONS": "/path/to/instructions.md"
        }
      }
    }
  }
```

### 2. `docker`를 사용한 설치

docker가 설치되어 있는지 확인하세요.
```bash
docker --version
```

Docker 이미지를 빌드하세요:
```bash
git clone git@github.com:runekaagaard/mcp-redmine.git
cd mcp-redmine
docker build -t mcp-redmine .
```
`claude_desktop_config.json`에 다음을 추가하세요:
  ```json
  {
    "mcpServers": {
      "redmine": {
        "command": "docker",
        "args":  [
            "run",
            "-i",
            "--rm",
            "-e", "REDMINE_URL",
            "-e", "REDMINE_API_KEY",
            "-e", "REDMINE_REQUEST_INSTRUCTIONS",
            "-v", "/path/to/instructions.md:/app/INSTRUCTIONS.md",
            "mcp-redmine"
        ],
        "env": {
          "REDMINE_URL": "https://your-redmine-instance.example.com",
          "REDMINE_API_KEY": "your-api-key",
          "REDMINE_REQUEST_INSTRUCTIONS": "/app/INSTRUCTIONS.md"
        }
      }
    }
  }
  ```

## 환경 변수

- `REDMINE_URL`: Redmine 인스턴스의 URL (필수)
- `REDMINE_API_KEY`: Redmine API 키 (필수, 발급 방법은 아래 참조)
- `REDMINE_REQUEST_INSTRUCTIONS`: `redmine_request` 도구를 위한 추가 지침이 포함된 파일 경로 (선택 사항). LLM이 세션 후에 이 파일을 생성하도록 하는 것이 매우 효과적이었습니다. ([예시1](INSTRUCTIONS_EXAMPLE1.md) [예시2](INSTRUCTIONS_EXAMPLE2.md))

> **참고**: Docker를 통해 실행할 때, `REDMINE_REQUEST_INSTRUCTIONS` 환경 변수는 호스트 머신의 경로가 아닌 **컨테이너 내부의 경로**를 가리켜야 합니다.
> 따라서 로컬 파일을 사용하려면 해당 파일을 컨테이너의 올바른 위치에 **마운트**해야 합니다.


## Redmine API 키 발급받기

1. Redmine 인스턴스에 로그인합니다.
2. "내 계정"으로 이동합니다 (일반적으로 우측 상단 메뉴에 있음).
3. 페이지 오른쪽에 "API 접근 키"가 보일 것입니다.
4. "보기"를 클릭하여 기존 키를 확인하거나 "생성"을 클릭하여 새 키를 만듭니다.
5. 이 키를 복사하여 설정에 사용합니다.

## API

### 도구 (Tools)

- **redmine_paths_list**
  - OpenAPI 사양에서 사용 가능한 API 경로 목록을 반환합니다.
  - 입력 없음
  - 경로 템플릿 목록을 포함하는 YAML 문자열을 반환합니다:
  ```
  - /issues.json
  - /projects.json
  - /time_entries.json
  ...
  ```

- **redmine_paths_info**
  - 주어진 경로 템플릿에 대한 전체 경로 정보를 가져옵니다.
  - 입력: `path_templates` (문자열 리스트)
  - 요청된 경로에 대한 API 사양을 포함하는 YAML 문자열을 반환합니다:
  ```yaml
  /issues.json:
    get:
      operationId: getIssues
      parameters:
        - $ref: '#/components/parameters/format'
      ...
  ```

- **redmine_request**
  - Redmine API에 요청을 보냅니다.
  - 입력:
    - `path` (string): API 엔드포인트 경로 (예: '/issues.json')
    - `method` (string, optional): 사용할 HTTP 메서드 (기본값: 'get')
    - `data` (object, optional): 요청 본문을 위한 딕셔너리 (POST/PUT용)
    - `params` (object, optional): 쿼리 매개변수를 위한 딕셔너리
  - 응답 상태 코드, 본문, 오류 메시지를 포함하는 YAML 문자열을 반환합니다:
  ```yaml
  status_code: 200
  body:
    issues:
      - id: 1
        subject: "Fix login page"
        ...
  error: ""
  ```

- **redmine_upload**
  - Redmine에 파일을 업로드하고 첨부를 위한 토큰을 받습니다.
  - 입력:
    - `file_path` (string): 업로드할 파일의 전체 경로
    - `description` (string, optional): 파일에 대한 선택적 설명
  - `redmine_request`와 동일한 형식의 YAML 문자열을 반환하며, 업로드 토큰을 포함합니다:
  ```yaml
  status_code: 201
  body:
    upload:
      id: 7
      token: "7.ed32257a2ab0f7526c0d72c32994c58b131bb2c0775f7aa84aae01ea8397ea54"
  error: ""
  ```

- **redmine_download**
  - Redmine에서 첨부 파일을 다운로드하여 로컬 파일로 저장합니다.
  - 입력:
    - `attachment_id` (integer): 다운로드할 첨부 파일의 ID
    - `save_path` (string): 파일을 저장할 전체 경로
    - `filename` (string, optional): 사용할 파일 이름 (제공되지 않으면 자동으로 결정됨)
  - 다운로드 결과를 포함하는 YAML 문자열을 반환합니다:
  ```yaml
  status_code: 200
  body:
    saved_to: "/path/to/downloaded/file.pdf"
    filename: "file.pdf"
  error: ""
  ```

## 예시

### 새 이슈 생성하기

```
"Website" 프로젝트에 새로운 버그 보고서를 만들어 보겠습니다:

1. 제목: "모바일 기기에서 홈페이지가 로드되지 않음"
2. 설명: "iOS 또는 Android 기기에서 홈페이지에 접속하면 로딩 스피너는 나타나지만 콘텐츠가 로드되지 않습니다. 이 문제는 마지막 배포 이후에 시작되었습니다."
3. 우선순위: 높음
4. 담당자: John Smith
```

### 이슈 검색하기

```
"Website" 프로젝트에서 현재 담당자가 지정되지 않은 모든 높은 우선순위의 이슈를 찾아주시겠어요?
```

### 이슈 상태 업데이트하기

```
이슈 #123을 "진행 중"으로 표시하고 "이 이슈에 대한 작업을 시작했습니다. 금요일까지 완료될 것으로 예상됩니다."라는 댓글을 추가해주세요.
```

### 작업 시간 기록하기

```
오늘 수행한 "사용자 인증 구현" 작업에 대해 이슈 #456에 3.5시간을 기록해주세요.
```

## MCP 디렉토리 목록

MCP Redmine은 다음 MCP 디렉토리 사이트 및 저장소에 등록되어 있습니다:

- [MCP.so](https://mcp.so/server/mcp-redmine)
- [Glama](https://glama.ai/mcp/servers/@runekaagaard/mcp-redmine)

## 개발하기

먼저 GitHub 저장소를 복제하고 의존성을 설치하세요:

```
git clone git@github.com:runekaagaard/mcp-redmine.git
cd mcp-redmine
uv sync
```

그런 다음 `claude_desktop_config.json`에 다음과 같이 설정하세요:

```
...
"command": "uv",
"args": ["run", "--directory", "/path/to/mcp-redmine", "-m", "mcp_redmine.server", "main"],
...
```

## 나의 다른 LLM 프로젝트들

- **[MCP Alchemy](https://github.com/runekaagaard/mcp-alchemy)** - Claude Desktop을 데이터베이스에 연결하여 스키마를 탐색하고 SQL을 실행합니다.
- **[MCP Notmuch Sendmail](https://github.com/runekaagaard/mcp-notmuch-sendmail)** - notmuch를 사용하는 Claude Desktop용 이메일 비서입니다.
- **[Diffpilot](https://github.com/runekaagaard/diffpilot)** - 파일 그룹화 및 태깅 기능이 있는 다중 열 git diff 뷰어입니다.
- **[Claude Local Files](https://github.com/runekaagaard/claude-local-files)** - Claude Desktop 아티팩트에서 로컬 파일에 접근합니다.

## 기여하기

기여는 언제나 환영입니다! 버그 보고, 기능 요청, 문서 개선, 코드 기여 등 모든 의견은 소중합니다. 다음을 자유롭게 수행해주세요:

- 버그를 보고하거나 기능을 제안하기 위해 이슈를 엽니다.
- 개선 사항이 담긴 풀 리퀘스트를 제출합니다.
- 문서를 개선하거나 사용 예시를 공유합니다.
- 질문하고 경험을 공유합니다.

목표는 Claude와 함께하는 Redmine 프로젝트 관리를 더욱 향상시키는 것이며, 여러분의 통찰력과 기여가 이를 달성하는 데 도움이 됩니다.

## 감사의 말

이 프로젝트는 다른 분들의 훌륭한 작업을 기반으로 합니다:

- [httpx](https://www.python-httpx.org/) - HTTP 요청 처리
- [Redmine OpenAPI Specification](https://github.com/d-yoshi/redmine-openapi) - 포괄적인 API 사양
- [Redmine](https://www.redmine.org/) - 유연한 프로젝트 관리 웹 애플리케이션

## 라이선스

Mozilla Public License Version 2.0