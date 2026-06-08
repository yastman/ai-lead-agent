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

    # CORS — comma-separated list of allowed origins ("*" = allow all)
    cors_origins: str = "*"

    # Rate limiting for public lead endpoints (requests/min per client IP; 0 = off)
    rate_limit_per_minute: int = 60

    # Auth
    form_api_key: str = "change-me"

    # LiteLLM / OpenAI
    litellm_model: str = "openai/gpt-4o-mini"
    openai_api_key: str = ""

    # Google Sheets
    google_sheets_spreadsheet_id: str = ""
    google_sheets_range: str = "Leads!A:U"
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

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse the comma-separated ``cors_origins`` setting into a list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
