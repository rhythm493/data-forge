from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DATA_FORGE_",
        env_file=".env",
        env_file_encoding="utf-8",
        frozen=True,
    )

    db_path: Path = Path("./data_forge.db")
    embedding_provider: str = "local"
    local_model: str = "Qwen/Qwen3-Embedding-0.6B"
    google_api_key: str = ""
    openai_api_key: str = ""
    batch_size: int = 16
    batch_delay: float = 0.5
    max_seq_length: int = 512


def get_settings() -> Settings:
    return Settings()
