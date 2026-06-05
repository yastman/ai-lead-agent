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
            classification_reason="No contact information provided.",
            recommended_next_step="Request contact details from the client.",
        )

    if has_budget and msg_length >= 20:
        return ClassificationResult(
            lead_type="hot",
            classification_reason="Concrete need, contact info, and budget present.",
            recommended_next_step="Contact the client within 1 business day to confirm details.",
        )

    if msg_length >= 20:
        return ClassificationResult(
            lead_type="warm",
            classification_reason="Clear need and contact info, but no budget specified.",
            recommended_next_step="Reach out to understand budget and timeline.",
        )

    return ClassificationResult(
        lead_type="cold",
        classification_reason="Request is too vague or lacks sufficient detail.",
        recommended_next_step="Follow up with a discovery questionnaire.",
    )


def build_fallback_summary(name: str, message: str, lead_type: LeadType) -> str:
    client = name.strip() if name.strip() else "Client"
    msg_preview = message.strip()[:100] if message.strip() else "No message provided."
    return f"{client} submitted a {lead_type} lead. Message: {msg_preview}"
