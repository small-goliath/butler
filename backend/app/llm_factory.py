import logging
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from .config import get_settings, Settings

logger = logging.getLogger(__name__)

class LLMFactory:
    """
    설정에 따른 LLM 인스턴스를 생성하는 팩토리 클래스
    """
    def __init__(self, settings: Settings):
        provider = settings.LLM_PROVIDER.lower()
        logger.info(f"LLM Provider를 초기화합니다: {provider}")
        if provider == "google":
            self._initialize_google(settings)
        elif provider == "ollama":
            self._initialize_ollama(settings)
        elif provider == "openai":
            self._initialize_openai(settings)
        elif provider == "claude":
            self._initialize_anthropic(settings)
        else:
            raise ValueError(f"알 수 없는 LLM Provider: {settings.LLM_PROVIDER}")

    def _initialize_google(self, settings: Settings):
        self.llm: BaseChatModel = ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE
        )

    def _initialize_ollama(self, settings: Settings):
        self.llm: BaseChatModel = ChatOllama(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            base_url=settings.LLM_HOST,
        )

    def _initialize_openai(self, settings: Settings):
        self.llm: BaseChatModel = ChatOpenAI(
            model_name=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE
        )

    def _initialize_anthropic(self, settings: Settings):
        self.llm: BaseChatModel = ChatAnthropic(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE
        )

@lru_cache
def get_llm_factory() -> LLMFactory:
    settings = get_settings()
    return LLMFactory(settings)