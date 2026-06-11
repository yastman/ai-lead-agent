"""Google Sheets adapter — appends a single row of 11 cells (Leads!A:K)."""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

_HEADER_BG = {"red": 0.13, "green": 0.22, "blue": 0.37}
_DATA_BG = {"red": 0.95, "green": 0.95, "blue": 0.97}
_BORDER_COLOR = {"red": 0.8, "green": 0.8, "blue": 0.8}


class GoogleSheetsClient:
    def __init__(
        self,
        spreadsheet_id: str,
        range_name: str = "Leads!A:K",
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
        self._formatted = False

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
        """Return the next row number based on how many rows exist."""
        service = self._build_service()
        result = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range="Leads!A:A")
            .execute()
        )
        rows = result.get("values", [])
        return len(rows) + 1  # header is row 1, first data row is 2

    def append_row(self, row: list[Any]) -> dict[str, Any]:
        """Append a single row to the configured sheet range.

        Returns the API response dict with ``updates`` key on success.
        Raises ``googleapiclient.errors.HttpError`` on API failures.
        """
        service = self._build_service()

        if not self._formatted:
            self._apply_formatting(service)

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

    def _apply_formatting(self, service: Any) -> None:
        """Apply header/data formatting once per session."""
        try:
            meta = service.spreadsheets().get(spreadsheetId=self.spreadsheet_id).execute()
            sheet_id = meta["sheets"][0]["properties"]["sheetId"]

            requests = [
                {
                    "repeatCell": {
                        "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 11},
                        "cell": {
                            "userEnteredFormat": {
                                "backgroundColor": _HEADER_BG,
                                "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}, "fontSize": 11},
                                "verticalAlignment": "MIDDLE",
                                "wrapStrategy": "WRAP",
                            }
                        },
                        "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment,wrapStrategy)",
                    }
                },
                {
                    "repeatCell": {
                        "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": 1000, "startColumnIndex": 0, "endColumnIndex": 11},
                        "cell": {
                            "userEnteredFormat": {
                                "backgroundColor": _DATA_BG,
                                "textFormat": {"foregroundColor": {"red": 0.1, "green": 0.1, "blue": 0.1}, "fontSize": 10},
                                "verticalAlignment": "MIDDLE",
                                "wrapStrategy": "WRAP",
                            }
                        },
                        "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment,wrapStrategy)",
                    }
                },
                {
                    "updateBorders": {
                        "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 100, "startColumnIndex": 0, "endColumnIndex": 11},
                        "top": {"style": "SOLID", "width": 1, "color": _BORDER_COLOR},
                        "bottom": {"style": "SOLID", "width": 1, "color": _BORDER_COLOR},
                        "left": {"style": "SOLID", "width": 1, "color": _BORDER_COLOR},
                        "right": {"style": "SOLID", "width": 1, "color": _BORDER_COLOR},
                    }
                },
                {
                    "updateSheetProperties": {
                        "properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1}},
                        "fields": "gridProperties.frozenRowCount",
                    }
                },
            ]

            service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={"requests": requests},
            ).execute()

            self._formatted = True
            logger.info("sheets_formatted")
        except Exception as exc:
            logger.warning("sheets_format_failed", error=str(exc))
