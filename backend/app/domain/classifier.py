"""Deterministic lead classifier used as fallback when AI is unavailable."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LeadType = Literal["hot", "warm", "cold"]


@dataclass
class ClassificationResult:
    lead_type: LeadType
    classification_reason: str
    recommended_next_step: str


def classify_lead(
    *,
    has_contact: bool,
    has_budget: bool,
    message: str,
    name: str,
) -> ClassificationResult:
    """Simple rule-based classifier.

    HOT  → concrete need + contact + budget
    WARM → clear need + contact, but no budget
    COLD → vague or missing info
    """
    msg_length = len(message.strip())

    if not has_contact:
        return ClassificationResult(
            lead_type="cold",
            classification_reason="Контактні дані не надані.",
            recommended_next_step="Запросити контактні дані у клієнта.",
        )

    if has_budget and msg_length >= 20:
        return ClassificationResult(
            lead_type="hot",
            classification_reason="Конкретна потреба, контакти та бюджет наявні.",
            recommended_next_step="Зв'язатися з клієнтом протягом 1 робочого дня.",
        )

    if msg_length >= 20:
        return ClassificationResult(
            lead_type="warm",
            classification_reason="Чітка потреба та контакти, але бюджет не вказано.",
            recommended_next_step="Зв'язатися для уточнення бюджету та термінів.",
        )

    return ClassificationResult(
        lead_type="cold",
        classification_reason="Запит занадто загальний або бракує деталей.",
        recommended_next_step="Надіслати уточнюючі питання клієнту.",
    )


def build_fallback_summary(name: str, message: str, lead_type: LeadType) -> str:
    client = name.strip() if name.strip() else "Клієнт"
    msg_preview = message.strip()[:100] if message.strip() else "Повідомлення відсутнє."
    type_ua = {"hot": "гарячий", "warm": "теплий", "cold": "холодний"}.get(lead_type, lead_type)
    return f"{client} залишив {type_ua} лід. Повідомлення: {msg_preview}"


@dataclass
class GravityClassificationResult:
    solution_type: Literal["professional", "wireless", "consultation"]
    classification_reason: str
    recommended_next_step: str


def classify_gravity_lead(
    *,
    object_type: str,
    area: float | None,
    interest: list[str],
    has_contact: bool,
    message: str,
) -> GravityClassificationResult:
    """Gravity-specific classifier: professional / wireless / consultation.

    professional — large area (>=100m²) + smart_home interest + contact
    wireless    — small area (<100m²) + wireless interest + contact
    consultation — everything else or missing data
    """
    if not has_contact:
        return GravityClassificationResult(
            solution_type="consultation",
            classification_reason="Контактні дані не надані.",
            recommended_next_step="Запросити контактні дані у клієнта.",
        )

    if area is None or area <= 0:
        return GravityClassificationResult(
            solution_type="consultation",
            classification_reason="Площа об'єкта не вказана.",
            recommended_next_step="Уточнити площу об'єкта та тип приміщення.",
        )

    is_large = area >= 100
    has_smart_home = "smart_home" in interest
    has_wireless = "wireless" in interest
    is_commercial = object_type == "commercial"

    if is_large and (has_smart_home or is_commercial):
        return GravityClassificationResult(
            solution_type="professional",
            classification_reason=(
                f"Велика площа ({area:.0f} м²), "
                f"{'комерційний об\'єкт' if is_commercial else 'інтерес до smart home'}."
            ),
            recommended_next_step=(
                "Зателефонувати, уточнити стадію ремонту та попросити план об'єкта."
            ),
        )

    if has_wireless and not is_large:
        return GravityClassificationResult(
            solution_type="wireless",
            classification_reason=(
                f"Площа {area:.0f} м², інтерес до wireless рішень."
            ),
            recommended_next_step=(
                "Запропонувати wireless-комплект, уточнити кількість кімнат."
            ),
        )

    return GravityClassificationResult(
        solution_type="consultation",
        classification_reason="Потрібна додаткова консультація для визначення рішення.",
        recommended_next_step="Зателефонувати для консультації та уточнення потреб.",
    )
