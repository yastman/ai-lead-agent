"""Custom exception types and FastAPI exception handlers."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class LeadValidationError(ValueError):
    """Raised when a lead payload fails business-level validation."""


class ExternalServiceError(RuntimeError):
    """Raised when an external dependency (Sheets, Telegram, LLM) fails."""


async def validation_exception_handler(
    request: Request, exc: LeadValidationError
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


async def external_service_exception_handler(
    request: Request, exc: ExternalServiceError
) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc)})
