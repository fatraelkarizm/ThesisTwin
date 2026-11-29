"""Pilih klien LLM dari setelan (ADR-003). Tanpa setelan lengkap -> None (fitur LLM mati)."""

from app.core.config import settings
from app.llm.base import LLMClient
from app.llm.openai_compat import OpenAICompatClient


def configured_client() -> LLMClient | None:
    if not (settings.llm_base_url and settings.llm_api_key and settings.llm_model):
        return None
    return OpenAICompatClient(
        settings.llm_base_url, settings.llm_api_key, settings.llm_model, settings.llm_timeout_s
    )
