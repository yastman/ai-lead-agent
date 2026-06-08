"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import Settings, get_settings
from backend.app.errors import (
    ExternalServiceError,
    LeadValidationError,
    external_service_exception_handler,
    validation_exception_handler,
)
from backend.app.observability import configure_logging
from backend.app.ratelimit import RateLimitMiddleware
from backend.app.schemas import HealthResponse

# ---------------------------------------------------------------------------
# Dependency-injected service singleton (overridable in tests)
# ---------------------------------------------------------------------------
_lead_service = None


def get_lead_service():
    return _lead_service


def set_lead_service(service) -> None:
    global _lead_service
    _lead_service = service


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


def create_app(settings: Settings | None = None) -> FastAPI:
    global _lead_service

    if settings is None:
        settings = get_settings()

    configure_logging()

    app = FastAPI(
        title="Bolgarsky Dom — Lead Processing API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Exception handlers
    app.add_exception_handler(LeadValidationError, validation_exception_handler)
    app.add_exception_handler(ExternalServiceError, external_service_exception_handler)

    # CORS — needed when the frontend is served from a different origin than the API
    # (when using the Vite/reverse proxy a single origin is used, "*" stays harmless).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["X-API-Key", "Content-Type"],
    )

    # Rate limit the public (unauthenticated) lead endpoints against spam/DoS.
    app.add_middleware(
        RateLimitMiddleware, limit_per_minute=settings.rate_limit_per_minute
    )

    # Build service with real clients
    from backend.app.clients.google_sheets_client import GoogleSheetsClient
    from backend.app.clients.litellm_client import LiteLLMClient
    from backend.app.clients.telegram_notifier import TelegramNotifier
    from backend.app.services.lead_processing import LeadProcessingService

    llm_client = LiteLLMClient(
        model=settings.litellm_model,
        api_key=settings.openai_api_key,
    )
    sheets_client = GoogleSheetsClient(
        spreadsheet_id=settings.google_sheets_spreadsheet_id,
        range_name=settings.google_sheets_range,
        service_account_email=settings.google_service_account_email,
        private_key=settings.google_private_key,
        key_file=settings.google_service_account_key_file,
    )
    telegram_notifier = TelegramNotifier(
        bot_token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
    )
    _lead_service = LeadProcessingService(
        llm_client=llm_client,
        sheets_client=sheets_client,
        telegram_notifier=telegram_notifier,
        demo_mode=settings.demo_mode,
    )

    # Routes
    from backend.app.routers.leads import router as leads_router

    app.include_router(leads_router)  # /leads, /leads/draft
    app.include_router(
        leads_router, prefix="/api"
    )  # /api/leads, /api/leads/draft (Vite proxy compat)

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health() -> HealthResponse:
        return HealthResponse(status="ok")

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

app = create_app()

if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "backend.app.main:app", host="0.0.0.0", port=settings.fastapi_port, reload=True
    )
