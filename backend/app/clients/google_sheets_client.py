"""Google Sheets adapter — appends a single row of 19 cells."""

from __future__ import annotations

from typing import Any

import anyio
import structlog

logger = structlog.get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class GoogleSheetsClient:
    def __init__(
        self,
        spreadsheet_id: str,
        range_name: str = "Leads!A:S",
        service_account_email: str = "",
        private_key: str = "",
        key_file: str = "",
    ) -> None:
        self.spreadsheet_id = spreadsheet_id
        self.range_name = range_name
        self._service_account_email = service_account_email
        self._private_key = private_key
        self._key_file = key_file
        self._service: Any = None  # built lazily
        # google-api-python-client is built on httplib2, which is NOT
        # thread-safe. Since append_row offloads the blocking call to a worker
        # thread, serialize writes through a lock so the shared service object
        # is never used by two threads concurrently.
        self._lock = anyio.Lock()

    def _build_service(self) -> Any:
        if self._service is not None:
            return self._service

        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        if self._key_file:
            creds = service_account.Credentials.from_service_account_file(
                self._key_file, scopes=SCOPES
            )
        elif self._service_account_email and self._private_key:
            info = {
                "type": "service_account",
                "client_email": self._service_account_email,
                "private_key": self._private_key,
                "token_uri": "https://oauth2.googleapis.com/token",
            }
            creds = service_account.Credentials.from_service_account_info(
                info, scopes=SCOPES
            )
        else:
            raise ValueError(
                "Google Sheets credentials not configured. "
                "Set GOOGLE_SERVICE_ACCOUNT_EMAIL + GOOGLE_PRIVATE_KEY or GOOGLE_SERVICE_ACCOUNT_KEY_FILE."
            )

        self._service = build("sheets", "v4", credentials=creds)
        return self._service

    async def append_row(self, row: list[Any]) -> dict[str, Any]:
        """Append a single row to the configured sheet range.

        The Google API client is synchronous and has no async transport, so the
        blocking ``.execute()`` call is offloaded to a worker thread via
        ``anyio.to_thread.run_sync``. This keeps the FastAPI event loop free
        while still exposing a uniform ``await``-able interface.

        Returns the API response dict with ``updates`` key on success.
        Raises ``googleapiclient.errors.HttpError`` on API failures.
        """
        async with self._lock:
            return await anyio.to_thread.run_sync(self._append_row_sync, row)

    def _append_row_sync(self, row: list[Any]) -> dict[str, Any]:
        service = self._build_service()
        result = (
            service.spreadsheets()
            .values()
            .append(
                spreadsheetId=self.spreadsheet_id,
                range=self.range_name,
                valueInputOption="RAW",
                insertDataOption="INSERT_ROWS",
                body={"values": [row]},
            )
            .execute()
        )
        updates = result.get("updates", {})
        logger.info(
            "sheets_row_appended",
            updated_rows=updates.get("updatedRows"),
            updated_range=updates.get("updatedRange"),
        )
        return result
