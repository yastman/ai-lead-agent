"""Pydantic models — request/response contract and AI output validation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Incoming request payloads
# ---------------------------------------------------------------------------


class LeadRequest(BaseModel):
    """Payload submitted by the React form via POST /leads."""

    name: str = Field(default="", description="Full name")
    phone: str = Field(default="", description="Phone number (raw or E.164)")
    email: str = Field(default="", description="Email address")
    company: str = Field(default="", description="Company name")
    budget: str = Field(default="", description="Budget as free text, e.g. '3000 USD'")
    message: str = Field(default="", description="Free-text message from the client")
    source: str = Field(default="", description="Traffic source")
    utm_source: str = Field(default="")
    utm_campaign: str = Field(default="")
    utm_medium: str = Field(default="")
    object_type: str = Field(
        default="", description="apartment | house | commercial"
    )
    area: float | None = Field(
        default=None, description="Area in square meters"
    )
    interest: list[str] = Field(
        default_factory=list,
        description="smart_home | electrical | energy_independence | wireless",
    )
    contact_method: str = Field(
        default="phone", description="phone | whatsapp | telegram"
    )
    request_purpose: str = Field(default="consultation")
    session_id: str = Field(default="", description="Frontend session identifier")
    lead_id: str | int | None = Field(
        default=None, description="Known lead ID from previous draft"
    )
    reason: str = Field(default="", description="autosave | beforeunload | etc.")

    def has_contact(self) -> bool:
        return bool(self.phone.strip() or self.email.strip())


class DraftLeadRequest(LeadRequest):
    """Draft/abandoned lead — same shape, different pipeline."""


# ---------------------------------------------------------------------------
# AI output (validated after json.loads)
# ---------------------------------------------------------------------------


class AIClassification(BaseModel):
    summary: str = ""
    client_need: str = ""
    urgency: Literal["low", "medium", "high"] = "medium"
    solution_type: Literal["professional", "wireless", "consultation"] = "consultation"
    classification_reason: str = ""
    recommended_next_step: str = ""


# ---------------------------------------------------------------------------
# API responses
# ---------------------------------------------------------------------------


class LeadAcceptedResponse(BaseModel):
    lead_id: str
    status: str = "accepted"
    message: str = "Заявку прийнято. Менеджер зв'яжеться з вами найближчим часом."


class LeadResponse(BaseModel):
    lead_id: str
    request_id: str
    summary: str
    client_need: str
    urgency: str
    lead_type: str
    classification_reason: str
    recommended_next_step: str
    status: str = "submitted"
    sheets_updated: bool = False
    telegram_sent: bool = False


class DraftLeadResponse(BaseModel):
    lead_id: str
    session_id: str
    status: str = "draft_saved"


class HealthResponse(BaseModel):
    status: str = "ok"
