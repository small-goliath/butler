from contextlib import asynccontextmanager
import json
import logging
from typing import Annotated
import tempfile
import os
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.auth import create_access_token, get_current_user, verify_google_token
from app.config import Settings, get_settings
from app.logging_config import setup_logging
from app.schemas import AskRequest, AskResponse, GoogleToken, Token, User, RedmineKey, GitlabToken, GoogleOAuthCallback
from app.service import AgentService, create_agent_service
from app.user_data_manager import save_user_credentials

# --- Setup ---
settings = get_settings()
setup_logging(settings)
logger = logging.getLogger(__name__)

# --- Agent Service & Lifespan ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    agent_service = create_agent_service(settings)
    agent_service.initialize(settings)

    app.state.agent_service = agent_service
    yield
    logger.info("애플리케이션이 정상적으로 종료되었습니다.")

def get_agent_service(request: Request) -> AgentService:
    return request.app.state.agent_service

# --- FastAPI App Initialization ---
app = FastAPI(lifespan=lifespan, title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.all_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Authentication Router ---
auth_router = APIRouter()

@auth_router.post("/google", response_model=Token)
async def login_with_google(
    token: GoogleToken,
    settings: Annotated[Settings, Depends(get_settings)],
):
    try:
        id_info = await verify_google_token(token.token, settings)
        email = id_info.get("email")

        if not email:
            raise HTTPException(status_code=400, detail="Email not found in Google token")

        if not email.endswith(settings.ALLOW_EMAIL_DOMAIN):
            logger.warning(f"인증되지 않은 도메인입니다: {email.split('@')[-1]}")
            raise HTTPException(status_code=403, detail=f"{settings.ALLOW_EMAIL_DOMAIN} 계정으로만 로그인할 수 있습니다.")

        user_details = {
            "name": id_info.get("name"),
            "picture": id_info.get("picture"),
        }

        access_token = create_access_token(
            data={"sub": email, "user_details": user_details}, settings=settings
        )
        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"구글 로그인 오류: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Authentication failed")

@auth_router.post("/google-oauth-url")
async def get_google_login_url(settings: Annotated[Settings, Depends(get_settings)]):
    """
    Google Drive API 권한을 포함한 로그인 URL 생성
    """
    try:
        from google_auth_oauthlib.flow import Flow

        oauth_info = {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI]
            }
        }

        flow = Flow.from_client_config(
            oauth_info,
            scopes=[
                'openid',
                'https://www.googleapis.com/auth/userinfo.email',
                'https://www.googleapis.com/auth/userinfo.profile',
                'https://www.googleapis.com/auth/drive'
            ],
            redirect_uri=settings.GOOGLE_REDIRECT_URI
        )

        # 인증 URL 생성
        auth_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )

        return {"authorization_url": auth_url, "state": state}

    except Exception as e:
        logger.error(f"Google OAuth URL 생성 중 오류 발생: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"OAuth URL 생성 중 오류 발생: {e}")

@auth_router.post("/google-callback", response_model=Token)
async def handle_google_login_callback(
    callback_request: GoogleOAuthCallback,
    settings: Annotated[Settings, Depends(get_settings)],
):
    """
    Google OAuth 콜백을 처리하여 로그인 토큰과 Drive API 토큰 생성
    """
    try:
        import requests

        token_data = {
            'code': callback_request.authorization_code,
            'client_id': settings.GOOGLE_CLIENT_ID,
            'client_secret': settings.GOOGLE_CLIENT_SECRET,
            'redirect_uri': settings.GOOGLE_REDIRECT_URI,
            'grant_type': 'authorization_code',
        }

        token_response = requests.post(
            'https://oauth2.googleapis.com/token',
            data=token_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )

        if not token_response.ok:
            raise HTTPException(status_code=400, detail=f"토큰 교환 실패: {token_response.text}")

        token_info = token_response.json()
        logger.info(f"토큰 응답: access_token 존재={bool(token_info.get('access_token'))}, refresh_token 존재={bool(token_info.get('refresh_token'))}")

        from google.oauth2.credentials import Credentials
        credentials = Credentials(
            token=token_info['access_token'],
            refresh_token=token_info.get('refresh_token'),
            token_uri='https://oauth2.googleapis.com/token',
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=token_info.get('scope', '').split() if token_info.get('scope') else None
        )

        from google.auth.transport.requests import Request
        from google.oauth2 import id_token

        id_info = id_token.verify_oauth2_token(
            token_info['id_token'], Request(), settings.GOOGLE_CLIENT_ID
        )

        email = id_info.get("email")
        if not email:
            raise HTTPException(status_code=400, detail="Email not found in token")

        if not email.endswith(settings.ALLOW_EMAIL_DOMAIN):
            logger.warning(f"인증되지 않은 도메인입니다: {email.split('@')[-1]}")
            raise HTTPException(status_code=403, detail=f"{settings.ALLOW_EMAIL_DOMAIN} 계정으로만 로그인할 수 있습니다.")

        drive_token_info = {
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes or ["https://www.googleapis.com/auth/drive"]
        }

        logger.debug("Google Drive 토큰 저장 중")

        save_user_credentials(email, "google_credentials", json.dumps(drive_token_info), settings)

        user_details = {
            "name": id_info.get("name"),
            "picture": id_info.get("picture"),
        }

        access_token = create_access_token(
            data={"sub": email, "user_details": user_details}, settings=settings
        )

        logger.info(f"'{email}' 사용자가 Drive API 권한과 함께 로그인했습니다.")
        return {"access_token": access_token, "token_type": "bearer"}

    except Exception as e:
        logger.error(f"Google OAuth 콜백 처리 중 오류 발생: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"OAuth 콜백 처리 중 오류 발생: {e}")

# --- API Router ---
api_router = APIRouter()

@api_router.post("/query", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    """
    사용자의 질문을 받아 답변을 생성하는 API 엔드포인트 (인증 필요)
    """
    if not request.question:
        logger.warning("API 호출 시 질문이 누락되었습니다.")
        raise HTTPException(status_code=400, detail="질문이 없습니다.")

    logger.info(f"'{current_user.email}' 사용자가 질문: {request.question}")
    try:
        response = await agent_service.ask(request.question, current_user, settings)
        logger.info(f"생성된 답변: {response['answer']}")
        return response
    except RuntimeError as e:
        logger.error(f"Agent가 준비되지 않았습니다: {e}")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"답변 생성 중 오류 발생: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"답변 생성 중 오류 발생: {e}")


@api_router.post("/query-stream")
async def ask_question_stream(
    background_tasks: BackgroundTasks,
    question: str = Form(None),
    file: UploadFile = File(None),
    agent_service: Annotated[AgentService, Depends(get_agent_service)] = None,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    settings: Annotated[Settings, Depends(get_settings)] = None,
):
    """
    사용자의 질문을 받아 스트리밍으로 사고 과정과 답변을 생성하는 API 엔드포인트 (인증 필요)
    파일 첨부 가능
    """

    question_text = question

    if not question_text or not question_text.strip():
        logger.warning("API 호출 시 질문이 누락되었습니다.")
        raise HTTPException(status_code=400, detail="질문이 없습니다.")

    logger.info(f"'{current_user.email}' 사용자가 질문 (스트리밍): {question_text}")

    # 파일이 첨부된 경우 처리 - 공유 디렉토리에 임시 파일로 저장
    file_info = None
    temp_file_path = None
    if file and file.filename:
        logger.info(f"파일 첨부됨: {file.filename}")
        file_content = await file.read()

        # 공유 디렉토리에 임시 파일 저장
        shared_temp_dir = Path("/tmp/shared")
        shared_temp_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=Path(file.filename).suffix,
            dir=str(shared_temp_dir)
        ) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name

        file_info = {
            "filename": file.filename,
            "size": len(file_content),
            "temp_path": temp_file_path
        }
        logger.debug(f"파일이 공유 임시 경로에 저장: {temp_file_path}")

    async def event_stream():
        try:
            async for chunk in agent_service.ask_stream(question_text, current_user, settings, file_info):
                # Server-Sent Events 형식으로 전송
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"스트리밍 답변 생성 중 오류 발생: {e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    def cleanup_temp_file(file_path: str):
        if file_path and os.path.exists(file_path):
            try:
                os.unlink(file_path)
                logger.debug(f"임시 파일 삭제: {file_path}")
            except Exception as e:
                logger.warning(f"임시 파일 삭제 실패: {e}")

    if temp_file_path:
        background_tasks.add_task(cleanup_temp_file, temp_file_path)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@api_router.post("/redmine-api-key")
async def save_redmine_api_key(
    key_request: RedmineKey,
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    """
    사용자의 Redmine API 키를 저장하는 API 엔드포인트
    """
    try:
        save_user_credentials(current_user.email, "redmine_api_key", key_request.api_key, settings)
        logger.info(f"'{current_user.email}' 사용자의 Redmine API 키가 저장되었습니다.")
        return {"message": "Redmine API 키가 성공적으로 저장되었습니다."}
    except Exception as e:
        logger.error(f"Redmine API 키 저장 중 오류 발생: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Redmine API 키 저장 중 오류 발생: {e}")

@api_router.post("/gitlab-token")
async def save_gitlab_token(
    token_request: GitlabToken,
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    """
    사용자의 GitLab Personal Access Token을 저장하는 API 엔드포인트
    """
    try:
        save_user_credentials(current_user.email, "gitlab_token", token_request.token, settings)
        logger.info(f"'{current_user.email}' 사용자의 GitLab Token이 저장되었습니다.")
        return {"message": "GitLab Token이 성공적으로 저장되었습니다."}
    except Exception as e:
        logger.error(f"GitLab Token 저장 중 오류 발생: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"GitLab Token 저장 중 오류 발생: {e}")

# --- Root and Health Check ---
@app.get("/")
def read_root():
    return {"message": "Q&A Backend is running."}

@app.get("/health")
def health_check():
    return {"status": "ok"}

# --- Include Routers ---
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(api_router, prefix="/api", tags=["Q&A"])