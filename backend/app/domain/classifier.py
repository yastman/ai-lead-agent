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
