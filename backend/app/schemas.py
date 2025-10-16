from typing import List, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., description="사용자 질문")


class Source(BaseModel):
    source: Optional[str] = Field(None, description="출처 URL")
    title: Optional[str] = Field(None, description="문서 제목")
    modifiedTime: Optional[str] = Field(None, description="최근 수정 시간")
    owner: Optional[str] = Field(None, description="소유자")
    full_path: Optional[str] = Field(None, description="문서 경로")


class AskResponse(BaseModel):
    answer: str = Field(..., description="생성된 답변")
    sources: List[Source] = Field(..., description="답변에 사용된 출처 목록")


class GoogleToken(BaseModel):
    token: str = Field(..., description="Google ID Token")


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: str | None = None


class User(BaseModel):
    email: str
    full_name: str | None = None
    picture: str | None = None


class RedmineKey(BaseModel):
    api_key: str = Field(..., description="Redmine API Key")


class GitlabToken(BaseModel):
    token: str = Field(..., description="GitLab Personal Access Token")


class GoogleOAuthCallback(BaseModel):
    authorization_code: str = Field(..., description="OAuth Authorization Code")
