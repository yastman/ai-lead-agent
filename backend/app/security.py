"""API-key authentication dependency."""

from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader

from backend.app.config import Settings, get_settings

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(
    api_key: str | None = Security(API_KEY_HEADER),
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> str:
    """Dependency that validates the X-API-Key header.

    Uses ``secrets.compare_digest`` for a constant-time comparison so the
    endpoint does not leak the key length/prefix via timing differences.
    """
    expected = settings.form_api_key
    if (
        not api_key
        or not expected
        or not secrets.compare_digest(api_key.encode("utf-8"), expected.encode("utf-8"))
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )
    return api_key
