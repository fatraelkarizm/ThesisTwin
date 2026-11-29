from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env proyek API, lalu .env di root repo (tempat tim menyimpan kunci LLM). Keduanya di-gitignore.
_HERE = Path(__file__).resolve()
_ENV_FILES = (_HERE.parents[2] / ".env", _HERE.parents[4] / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILES, env_prefix="THESISTWIN_", extra="ignore")

    database_url: str = "sqlite:///./thesistwin.db"
    storage_dir: str = "./uploads"
    max_upload_mb: int = 20
    cors_origins: list[str] = ["http://localhost:3000"]

    # LLM (ADR-003): API berformat OpenAI. Mati bila salah satu kosong -> ekstraksi judul bab saja.
    llm_base_url: str | None = Field(
        default=None, validation_alias=AliasChoices("THESISTWIN_LLM_BASE_URL", "BASE_URL")
    )
    llm_api_key: str | None = Field(
        default=None, validation_alias=AliasChoices("THESISTWIN_LLM_API_KEY", "API_KEY")
    )
    llm_model: str | None = Field(
        default=None, validation_alias=AliasChoices("THESISTWIN_LLM_MODEL", "LLM_MODEL", "MODEL")
    )
    llm_timeout_s: float = 120.0  # model "reasoning" butuh ~30 dtk per potongan


settings = Settings()
