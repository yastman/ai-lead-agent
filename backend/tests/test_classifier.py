"""Tests for domain/classifier.py."""

from __future__ import annotations

from backend.app.domain.classifier import classify_lead


class TestClassifyLead:
    def test_hot_when_concrete_need_contact_and_budget(self) -> None:
        result = classify_lead(
            has_contact=True,
            has_budget=True,
            message="I need CRM automation for 50 leads/day with Telegram integration",
            name="Ivan",
        )
        assert result.lead_type == "hot"

    def test_warm_when_clear_need_but_no_budget(self) -> None:
        result = classify_lead(
            has_contact=True,
            has_budget=False,
            message="I need CRM automation for my sales team integration",
            name="Ivan",
        )
        assert result.lead_type == "warm"

    def test_cold_when_vague_short_request(self) -> None:
        result = classify_lead(
            has_contact=True,
            has_budget=False,
            message="help",
            name="Ivan",
        )
        assert result.lead_type == "cold"

    def test_cold_when_no_contact(self) -> None:
        result = classify_lead(
            has_contact=False,
            has_budget=True,
            message="I need automation with budget 5000 USD",
            name="Ivan",
        )
        assert result.lead_type == "cold"

    def test_result_has_reason_and_next_step(self) -> None:
        result = classify_lead(
            has_contact=True,
            has_budget=False,
            message="short",
            name="Test",
        )
        assert result.classification_reason
        assert result.recommended_next_step
