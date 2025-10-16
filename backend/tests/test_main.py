from unittest.mock import MagicMock, patch

# app.main을 임포트하기 전에 필요한 모킹 설정
with patch("app.logging_config.setup_logging") as mock_setup_logging, \
     patch("app.config.get_settings") as mock_get_settings:

    # 테스트용 Settings 모킹
    from app.config import Settings
    mock_settings = Settings(
        GOOGLE_CLIENT_ID="test-client-id",
        GOOGLE_CLIENT_SECRET="test-client-secret",
        SECRET_KEY="test-secret-key",
        GOOGLE_REDIRECT_URI="http://localhost:5173/oauth/callback",
        LLM_HOST="http://127.0.0.1:11434",
        LLM_MODEL="claude-3-5-sonnet-20241022",
        LLM_PROVIDER="claude",
        ANTHROPIC_API_KEY="test-anthropic-key",
        REDMINE_HOST="https://test-redmine.com/"
    )
    mock_get_settings.return_value = mock_settings

    from app.main import app, get_agent_service

import pytest
from fastapi.testclient import TestClient

from app.service import AgentService
from app.schemas import User
from app.config import Settings


@pytest.fixture
def mock_settings() -> Settings:
    """테스트용 Settings 객체"""
    return Settings(
        GOOGLE_CLIENT_ID="test-client-id",
        GOOGLE_CLIENT_SECRET="test-client-secret",
        SECRET_KEY="test-secret-key",
        GOOGLE_REDIRECT_URI="http://localhost:5173/oauth/callback",
        LLM_HOST="http://127.0.0.1:11434",
        LLM_MODEL="claude-3-5-sonnet-20241022",
        LLM_PROVIDER="claude",
        ANTHROPIC_API_KEY="test-anthropic-key",
        REDMINE_HOST="https://test-redmine.com/"
    )


@pytest.fixture
def mock_agent_service() -> MagicMock:
    """AgentService의 MagicMock을 생성하는 Fixture"""
    mock = MagicMock(spec=AgentService)
    # lifespan에서 호출되는 initialize()가 아무것도 하지 않도록 설정
    mock.initialize.return_value = None
    return mock


@pytest.fixture
def mock_user() -> User:
    """테스트용 User 객체"""
    return User(email="test@gmail.com", name="Test User", picture="")


@pytest.fixture
def client(mock_agent_service: MagicMock, mock_user: User, mock_settings: Settings) -> TestClient:
    """의존성이 재정의된 TestClient를 생성하는 Fixture"""
    app.dependency_overrides[get_agent_service] = lambda: mock_agent_service

    # 인증 의존성 오버라이드
    from app.main import get_current_user, get_settings
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_settings] = lambda: mock_settings

    # TestClient가 app을 로드할 때 lifespan이 실행되므로,
    # AgentService 생성을 모킹하여 실제 서비스가 초기화되지 않도록 함
    with patch("app.main.create_agent_service", return_value=mock_agent_service), TestClient(
        app
    ) as c:
        yield c

    # 의존성 오버라이드 정리
    app.dependency_overrides.clear()


def test_read_main(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Q&A Backend is running."}


def test_ask_question_success(client: TestClient, mock_agent_service: MagicMock, mock_user: User):
    """질문/답변 API 성공 케이스 테스트"""
    question = "모킹모킹"
    mock_answer = "응답 모킹"
    mock_response = {"answer": mock_answer, "sources": []}
    mock_agent_service.ask.return_value = mock_response

    response = client.post("/api/query", json={"question": question})

    assert response.status_code == 200
    assert response.json() == mock_response
    # ask 메서드가 올바른 인수로 호출되었는지 확인
    args, kwargs = mock_agent_service.ask.call_args
    assert args[0] == question  # question
    assert args[1].email == mock_user.email  # user
    # settings는 세 번째 인수


def test_ask_question_with_no_question_provided(client: TestClient):
    """질문이 없는 경우의 API 테스트"""
    response = client.post("/api/query", json={"question": ""})
    assert response.status_code == 400
    assert response.json() == {"detail": "질문이 없습니다."}


def test_ask_question_when_agent_is_not_ready(
    client: TestClient, mock_agent_service: MagicMock
):
    """Agent가 준비되지 않았을 때"""
    question = "질문 실패"
    mock_agent_service.ask.side_effect = RuntimeError("Agent is not ready.")

    response = client.post("/api/query", json={"question": question})

    assert response.status_code == 503
    assert response.json() == {"detail": "Agent is not ready."}


def test_ask_question_with_unexpected_error(
    client: TestClient, mock_agent_service: MagicMock
):
    """예상치 못한 오류 발생 시"""
    question = "질문 실패"
    mock_agent_service.ask.side_effect = Exception("An unexpected error occurred.")

    response = client.post("/api/query", json={"question": question})

    assert response.status_code == 500
    assert response.json() == {
        "detail": "답변 생성 중 오류 발생: An unexpected error occurred."
    }


def test_ask_question_stream_success(client: TestClient, mock_agent_service: MagicMock, mock_user: User):
    """스트리밍 질문/답변 API 성공 케이스 테스트"""
    question = "레드마인에서 내 일감을 조회해줘"

    async def mock_stream_generator():
        yield {"type": "thought", "content": "Redmine API를 통해 일감을 조회하겠습니다."}
        yield {"type": "thought", "content": "사용자의 담당 일감을 검색중입니다."}
        yield {"type": "answer", "content": "총 3개의 일감이 있습니다: 일감1, 일감2, 일감3"}

    mock_agent_service.ask_stream.return_value = mock_stream_generator()

    # multipart/form-data로 전송
    response = client.post("/api/query-stream", data={"question": question})

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"

    events = []
    for line in response.text.strip().split('\n'):
        if line.startswith('data: '):
            import json
            events.append(json.loads(line[6:]))

    assert len(events) == 3
    assert events[0]["type"] == "thought"
    assert events[0]["content"] == "Redmine API를 통해 일감을 조회하겠습니다."
    assert events[1]["type"] == "thought"
    assert events[1]["content"] == "사용자의 담당 일감을 검색중입니다."
    assert events[2]["type"] == "answer"
    assert events[2]["content"] == "총 3개의 일감이 있습니다: 일감1, 일감2, 일감3"

    args, kwargs = mock_agent_service.ask_stream.call_args
    assert args[0] == question
    assert args[1].email == mock_user.email


def test_ask_question_stream_with_error(client: TestClient, mock_agent_service: MagicMock):
    """스트리밍 API에서 에러 발생 시"""
    question = "질문 실패"

    async def mock_error_generator():
        yield {"type": "thought", "content": "작업을 시작합니다."}
        yield {"type": "error", "content": "Agent를 실행하는 동안 오류가 발생했습니다."}

    mock_agent_service.ask_stream.return_value = mock_error_generator()

    # multipart/form-data로 전송
    response = client.post("/api/query-stream", data={"question": question})

    assert response.status_code == 200

    events = []
    for line in response.text.strip().split('\n'):
        if line.startswith('data: '):
            import json
            events.append(json.loads(line[6:]))

    assert len(events) == 2
    assert events[0]["type"] == "thought"
    assert events[1]["type"] == "error"
    assert events[1]["content"] == "Agent를 실행하는 동안 오류가 발생했습니다."


def test_ask_question_stream_with_no_question(client: TestClient):
    """스트리밍 API에서 질문이 없는 경우"""
    # multipart/form-data로 전송
    response = client.post("/api/query-stream", data={"question": ""})
    assert response.status_code == 400
    assert response.json() == {"detail": "질문이 없습니다."}