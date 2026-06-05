"""Tests for the async GoogleSheetsClient wrapper (to_thread + serialization lock)."""

from __future__ import annotations

import threading

import anyio
import pytest

from backend.app.clients.google_sheets_client import GoogleSheetsClient


@pytest.mark.anyio()
async def test_append_row_offloads_to_worker_thread() -> None:
    client = GoogleSheetsClient(spreadsheet_id="sheet-1")
    seen: dict[str, str] = {}

    def fake_sync(row: list[str]) -> dict:
        seen["thread"] = threading.current_thread().name
        return {"updates": {"updatedRows": 1}}

    # Replace the blocking call; we only want to verify the async wrapper.
    client._append_row_sync = fake_sync  # type: ignore[assignment]

    result = await client.append_row(["a", "b"])

    assert result["updates"]["updatedRows"] == 1
    # The sync SDK call must run off the main event-loop thread.
    assert seen["thread"] != threading.current_thread().name


@pytest.mark.anyio()
async def test_concurrent_appends_are_serialized_by_lock() -> None:
    client = GoogleSheetsClient(spreadsheet_id="sheet-1")
    active = 0
    max_concurrent = 0

    def fake_sync(row: list[str]) -> dict:
        nonlocal active, max_concurrent
        active += 1
        max_concurrent = max(max_concurrent, active)
        # Busy-wait briefly to widen the overlap window if the lock is missing.
        end = threading.Event()
        end.wait(0.02)
        active -= 1
        return {"updates": {"updatedRows": 1}}

    client._append_row_sync = fake_sync  # type: ignore[assignment]

    async with anyio.create_task_group() as tg:
        for _ in range(5):
            tg.start_soon(client.append_row, ["x"])

    # The lock must prevent two writes from touching the sync SDK at once.
    assert max_concurrent == 1
