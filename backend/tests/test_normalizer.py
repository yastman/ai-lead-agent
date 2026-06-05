"""Tests for domain/normalizer.py."""

from __future__ import annotations

from backend.app.domain.normalizer import (
    normalize_budget,
    normalize_email,
    normalize_phone,
    normalize_source,
)


class TestNormalizePhone:
    def test_strips_separators_and_keeps_plus(self) -> None:
        assert normalize_phone("+38 (067) 123-45-67") == "+380671234567"

    def test_already_e164(self) -> None:
        assert normalize_phone("+380671234567") == "+380671234567"

    def test_00_prefix_treated_as_international(self) -> None:
        assert normalize_phone("00380671234567") == "+380671234567"

    def test_bulgarian_number(self) -> None:
        assert normalize_phone("+359888123456") == "+359888123456"

    def test_empty_returns_empty(self) -> None:
        assert normalize_phone("") == ""
        assert normalize_phone("   ") == ""

    def test_whitespace_only_digits(self) -> None:
        assert normalize_phone("  +  ") == "+"


class TestNormalizeEmail:
    def test_lowercases(self) -> None:
        assert normalize_email("IVAN@EXAMPLE.COM") == "ivan@example.com"

    def test_strips_whitespace(self) -> None:
        assert normalize_email("  user@example.com  ") == "user@example.com"

    def test_empty(self) -> None:
        assert normalize_email("") == ""


class TestNormalizeBudget:
    def test_value_then_currency(self) -> None:
        b = normalize_budget("3000 USD")
        assert b.value == 3000.0
        assert b.currency == "USD"

    def test_currency_then_value(self) -> None:
        b = normalize_budget("USD 5000")
        assert b.value == 5000.0
        assert b.currency == "USD"

    def test_plain_number(self) -> None:
        b = normalize_budget("2500")
        assert b.value == 2500.0
        assert b.currency == ""

    def test_empty(self) -> None:
        b = normalize_budget("")
        assert b.value is None
        assert b.currency == ""

    def test_raw_preserved(self) -> None:
        b = normalize_budget("3000 USD")
        assert b.raw == "3000 USD"


class TestNormalizeSource:
    def test_empty_becomes_unknown(self) -> None:
        assert normalize_source("") == "unknown"
        assert normalize_source("   ") == "unknown"

    def test_non_empty_preserved(self) -> None:
        assert normalize_source("landing_page") == "landing_page"
