"""Data normalization helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass


def normalize_phone(raw: str) -> str:
    """Strip non-digit characters and ensure E.164 format.

    Accepts:
      - Already international: +380671234567 → +380671234567
      - With separators:      +38 (067) 123-45-67 → +380671234567
      - With 00-prefix:       00380671234567 → +380671234567
      - Digits only (no prefix strip, server trusts the sent value)
    """
    if not raw or not raw.strip():
        return ""

    cleaned = raw.strip()

    if cleaned.startswith("+"):
        digits = re.sub(r"\D", "", cleaned)
        return f"+{digits}"

    digits = re.sub(r"\D", "", cleaned)
    if not digits:
        return ""

    if digits.startswith("00"):
        return f"+{digits[2:]}"

    # Local Ukrainian number (starts with 0, 10 digits) → add +38
    if digits.startswith("0") and len(digits) == 10:
        return f"+38{digits}"

    return f"+{digits}"


def normalize_email(raw: str) -> str:
    return raw.strip().lower() if raw else ""


def normalize_name(raw: str) -> str:
    return " ".join(raw.split()) if raw else ""


def normalize_message(raw: str) -> str:
    return " ".join(raw.split()) if raw else ""


@dataclass
class Budget:
    raw: str
    value: float | None
    currency: str


_CURRENCY_PATTERN = re.compile(
    r"(?P<value>[\d.,]+)\s*(?P<currency>[A-Za-z]{3})|(?P<currency2>[A-Za-z]{3})\s*(?P<value2>[\d.,]+)"
)


def normalize_budget(raw: str) -> Budget:
    """Parse a free-text budget string into value + currency."""
    if not raw or not raw.strip():
        return Budget(raw="", value=None, currency="")

    m = _CURRENCY_PATTERN.search(raw)
    if not m:
        # Try plain number
        digits = re.sub(r"[^\d.,]", "", raw)
        try:
            return Budget(raw=raw, value=float(digits.replace(",", ".")), currency="")
        except ValueError:
            return Budget(raw=raw, value=None, currency="")

    if m.group("value"):
        value_str = m.group("value").replace(",", ".")
        currency = m.group("currency").upper()
    else:
        value_str = m.group("value2").replace(",", ".")
        currency = m.group("currency2").upper()

    value: float | None
    try:
        value = float(value_str)
    except ValueError:
        value = None

    return Budget(raw=raw, value=value, currency=currency)


def normalize_source(raw: str) -> str:
    stripped = raw.strip() if raw else ""
    return stripped if stripped else "unknown"


_VALID_INTERESTS = frozenset(
    {"smart_home", "electrical", "energy_independence", "wireless"}
)


def normalize_area(raw: str | float | None) -> float | None:
    """Parse area string to positive float, or None if invalid."""
    if raw is None:
        return None
    if isinstance(raw, int | float):
        return float(raw) if raw > 0 else None
    stripped = str(raw).strip()
    if not stripped:
        return None
    try:
        value = float(stripped.replace(",", "."))
    except ValueError:
        return None
    return value if value > 0 else None


def normalize_interest(raw: list[str] | None) -> list[str]:
    """Filter, deduplicate, and sort interest tags."""
    if not raw:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in raw:
        tag = item.strip().lower()
        if tag in _VALID_INTERESTS and tag not in seen:
            seen.add(tag)
            result.append(tag)
    return result
