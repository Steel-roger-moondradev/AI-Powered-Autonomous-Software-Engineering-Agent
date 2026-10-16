from functools import lru_cache

from groq import AsyncGroq

from app.config import get_settings


@lru_cache(maxsize=1)
def get_llm_client() -> AsyncGroq:
    settings = get_settings()

    api_key = settings.llm_api_key.get_secret_value()

    return AsyncGroq(
        api_key=api_key,
    )