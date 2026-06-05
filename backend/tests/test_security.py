"""Unit tests for the API-key dependency (constant-time comparison)."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from backend.app.config import Settings
from backend.app.security import require_api_key


def _settings(key: str) -> Settings:
    return Settings(form_api_key=key)


def test_valid_key_passes() -> None:
    assert require_api_key("s3cret", _settings("s3cret")) == "s3cret"


def test_wrong_key_raises_401() -> None:
    with pytest.raises(HTTPException) as exc:
        require_api_key("nope", _settings("s3cret"))
    assert exc.value.status_code == 401


def test_missing_key_raises_401() -> None:
    with pytest.raises(HTTPException) as exc:
        require_api_key(None, _settings("s3cret"))
    assert exc.value.status_code == 401


def test_empty_configured_key_rejects_everything() -> None:
    # A misconfigured (empty) server key must never authorize, even an empty
    # incoming key — guards against compare_digest("", "") == True.
    with pytest.raises(HTTPException):
        require_api_key("", _settings(""))
    with pytest.raises(HTTPException):
        require_api_key("anything", _settings(""))
