from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        case_sensitive=False,
        extra="ignore",
    )

    coingecko_api_key: SecretStr
    coingecko_base_url: str = (
        "https://pro-api.coingecko.com/api/v3"
    )
    solana_rpc_url: str | None = None
    database_backend: Literal["sqlite", "postgresql"] = "sqlite"
    database_url: SecretStr | None = None
    ai_provider: Literal["ollama", "gemini", "groq"] = "ollama"
    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-20b"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:8b"


settings = Settings()