"""Application configuration via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    fastapi_port: int = 8000
    demo_mode: bool = True
    # Per-session throttle window for draft Telegram notifications (seconds).
    # Set to 0 to notify on every draft save.
    draft_notify_throttle_seconds: float = 600.0

    # Auth
    form_api_key: str = "change-me"

    # LiteLLM / OpenAI
    litellm_model: str = "openai/gpt-4o-mini"
    openai_api_key: str = ""

    # Google Sheets
    google_sheets_spreadsheet_id: str = ""
    google_sheets_range: str = "Leads!A:S"
    google_service_account_email: str = ""
    # PEM key stored with literal \n on one line; un-escaped at load time.
    google_private_key: str = ""
    # Optional: path to a service-account JSON key file (alternative to inline).
    google_service_account_key_file: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    @field_validator("google_private_key", mode="before")
    @classmethod
    def unescape_newlines(cls, v: str) -> str:
        """Replace literal \\n sequences with real newlines (Google Auth pitfall)."""
        if isinstance(v, str):
            return v.replace("\\n", "\n")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
