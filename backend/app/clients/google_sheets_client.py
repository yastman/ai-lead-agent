"""Google Sheets adapter — appends a single row of 19 cells."""

from __future__ import annotations

from typing import Any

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

    def get_next_row_number(self) -> int:
        """Return the next lead number based on max existing number + 1."""
        service = self._build_service()
        result = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range="Leads!A:A")
            .execute()
        )
        rows = result.get("values", [])
        max_num = 0
        for row in rows[1:]:  # skip header
            if row and str(row[0]).isdigit():
                max_num = max(max_num, int(row[0]))
        return max_num + 1  # always >= 1

    def append_row(self, row: list[Any]) -> dict[str, Any]:
        """Append a single row to the configured sheet range.

        Returns the API response dict with ``updates`` key on success.
        Raises ``googleapiclient.errors.HttpError`` on API failures.
        """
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
