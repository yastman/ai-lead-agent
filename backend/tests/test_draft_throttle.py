"""Tests for per-session draft Telegram throttling and the _DraftThrottle helper."""

from __future__ import annotations

import pytest

from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService, _DraftThrottle


def _service(fake_llm, fake_sheets, fake_telegram, throttle: float):
    return LeadProcessingService(
        llm_client=fake_llm,
        sheets_client=fake_sheets,
        telegram_notifier=fake_telegram,
        demo_mode=False,
        draft_notify_throttle_seconds=throttle,
    )


def _draft(session_id: str) -> LeadRequest:
    return LeadRequest(
        name="Draft User",
        phone="+359888123456",
        message="Looking into automation",
        session_id=session_id,
    )


@pytest.mark.anyio()
async def test_repeated_drafts_same_session_notify_once(
    fake_llm, fake_sheets, fake_telegram
) -> None:
    service = _service(fake_llm, fake_sheets, fake_telegram, throttle=600.0)

    await service.process_draft(_draft("sess-throttle"))
    await service.process_draft(_draft("sess-throttle"))
    await service.process_draft(_draft("sess-throttle"))

    # Only the first draft for the session fires a Telegram notification.
    assert len(fake_telegram.sent_messages) == 1


@pytest.mark.anyio()
async def test_drafts_different_sessions_each_notify(
    fake_llm, fake_sheets, fake_telegram
) -> None:
    service = _service(fake_llm, fake_sheets, fake_telegram, throttle=600.0)

    await service.process_draft(_draft("sess-a"))
    await service.process_draft(_draft("sess-b"))

    assert len(fake_telegram.sent_messages) == 2


@pytest.mark.anyio()
async def test_throttle_disabled_notifies_every_time(
    fake_llm, fake_sheets, fake_telegram
) -> None:
    service = _service(fake_llm, fake_sheets, fake_telegram, throttle=0.0)

    await service.process_draft(_draft("sess-x"))
    await service.process_draft(_draft("sess-x"))

    assert len(fake_telegram.sent_messages) == 2


def test_draft_throttle_window_expiry() -> None:
    throttle = _DraftThrottle(ttl_seconds=100.0)

    # Inject a deterministic clock via the ``now`` kwarg.
    assert throttle.allow("s", now=0.0) is True
    assert throttle.allow("s", now=50.0) is False  # within window
    assert throttle.allow("s", now=150.0) is True  # window elapsed


def test_draft_throttle_zero_ttl_always_allows() -> None:
    throttle = _DraftThrottle(ttl_seconds=0.0)
    assert throttle.allow("s", now=0.0) is True
    assert throttle.allow("s", now=0.0) is True
