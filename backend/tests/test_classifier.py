"""Tests for domain/classifier.py."""

from __future__ import annotations

from backend.app.domain.classifier import classify_gravity_lead, classify_lead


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


class TestClassifyGravityLead:
    def test_professional_when_large_area_and_smart_home(self) -> None:
        result = classify_gravity_lead(
            object_type="house",
            area=200.0,
            interest=["smart_home", "electrical"],
            has_contact=True,
            message="Хочу повний розумний дім з автоматизацією",
        )
        assert result.solution_type == "professional"
        assert "Зателефонувати" in result.recommended_next_step

    def test_wireless_when_small_area_and_wireless_interest(self) -> None:
        result = classify_gravity_lead(
            object_type="apartment",
            area=60.0,
            interest=["wireless"],
            has_contact=True,
            message="Цікавить wireless рішення",
        )
        assert result.solution_type == "wireless"

    def test_consultation_when_no_interest(self) -> None:
        result = classify_gravity_lead(
            object_type="apartment",
            area=80.0,
            interest=[],
            has_contact=True,
            message="Хочу дізнатися більше",
        )
        assert result.solution_type == "consultation"

    def test_consultation_when_no_area(self) -> None:
        result = classify_gravity_lead(
            object_type="",
            area=None,
            interest=["smart_home"],
            has_contact=True,
            message="Цікавить smart home",
        )
        assert result.solution_type == "consultation"

    def test_consultation_when_no_contact(self) -> None:
        result = classify_gravity_lead(
            object_type="house",
            area=150.0,
            interest=["smart_home"],
            has_contact=False,
            message="Хочу розумний дім",
        )
        assert result.solution_type == "consultation"

    def test_professional_when_commercial_and_large(self) -> None:
        result = classify_gravity_lead(
            object_type="commercial",
            area=300.0,
            interest=["smart_home", "electrical", "energy_independence"],
            has_contact=True,
            message="Потрібна автоматизація офісу",
        )
        assert result.solution_type == "professional"
