from functools import lru_cache
from typing import Annotated, Any, Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import (
    AnyUrl,
    BeforeValidator,
    computed_field
)

def parse_cors(v: Any) -> list[str] | str:
    if isinstance(v, str) and not v.startswith("["):
        return [i.strip() for i in v.split(",")]
    elif isinstance(v, list | str):
        return v
    raise ValueError(v)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".config/.env",
        env_ignore_empty=True,
        extra="ignore",
    )
    # Core Settings
    PROJECT_NAME: str = "Butler"
    LOGGER_CONFIG_PATH: str = ".config/logging.conf"
    
    # CORS Origins
    FRONTEND_HOST: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: Annotated[
        list[AnyUrl] | str, BeforeValidator(parse_cors)
    ] = []

    @computed_field
    @property
    def all_cors_origins(self) -> list[str]:
        return [str(origin).rstrip("/") for origin in self.BACKEND_CORS_ORIGINS] + [
            self.FRONTEND_HOST
        ]

    # LLM Provider Settings
    LLM_HOST: str = "http://10.32.3.155:11434"
    LLM_MODEL: str = "claude-3-5-sonnet-20241022"
    LLM_TEMPERATURE: float = 0.1
    LLM_PROVIDER: Literal["google", "ollama", "openai", "claude"] = "claude"
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None

    # MCP Settings
    REDMINE_HOST: str = "https://your.redmine.host.com/"
    MCP_REDMINE_INSTRUCTIONS_PATH: str = ""  # 자동으로 계산됨

    @computed_field
    @property
    def mcp_redmine_instructions_path(self) -> str:
        """MCP Redmine instructions.md 파일의 절대 경로를 반환"""
        from pathlib import Path
        import os

        if self.MCP_REDMINE_INSTRUCTIONS_PATH:
            return self.MCP_REDMINE_INSTRUCTIONS_PATH

        current_file = Path(__file__)
        project_root = current_file.parent.parent.parent
        instructions_path = project_root / "mcp" / "mcp-redmine" / "instructions.md"

        if instructions_path.exists():
            return str(instructions_path)

        alternative_paths = [
            "/app/mcp/mcp-redmine/instructions.md",
            "./mcp/mcp-redmine/instructions.md",
            os.getenv("MCP_REDMINE_INSTRUCTIONS_FILE", str(instructions_path))
        ]

        for alt_path in alternative_paths:
            if Path(alt_path).exists():
                return alt_path
            
        return str(instructions_path)

    # Security & Authentication
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str = "http://localhost:5173/oauth/callback"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    ALLOW_EMAIL_DOMAIN: str

@lru_cache
def get_settings() -> Settings:
    return Settings()
