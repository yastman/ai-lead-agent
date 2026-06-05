"""Lead endpoints: POST /leads, POST /leads/draft, and /api/* compat routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse

from backend.app.schemas import (
    DraftLeadRequest,
    LeadRequest,
    LeadResponse,
)
from backend.app.security import require_api_key
from backend.app.services.lead_processing import LeadProcessingService

router = APIRouter()


def _get_service() -> LeadProcessingService:
    """Import here to avoid circular deps; real DI wired in main.py override."""
    from backend.app.main import get_lead_service

    return get_lead_service()


# ---------------------------------------------------------------------------
# POST /leads  (also /api/leads via APIRouter prefix in main.py)
# ---------------------------------------------------------------------------


@router.post(
    "/leads",
    response_model=LeadResponse,
    status_code=200,
    summary="Submit a lead",
)
async def submit_lead(
    payload: LeadRequest,
    _key: str = Depends(require_api_key),
    service: LeadProcessingService = Depends(_get_service),  # noqa: B008
) -> LeadResponse:
    """Process a fully submitted lead."""
    if not payload.has_contact():
        return JSONResponse(
            status_code=422,
            content={"detail": "Provide a phone or email to submit a lead."},
        )
    return await service.process_lead(payload)


# ---------------------------------------------------------------------------
# POST /leads/draft  (unauthenticated — beacon-compatible)
# ---------------------------------------------------------------------------


@router.post(
    "/leads/draft",
    status_code=202,
    summary="Save a draft/abandoned lead",
)
async def save_draft_lead(
    payload: DraftLeadRequest,
    service: LeadProcessingService = Depends(_get_service),  # noqa: B008
) -> Response:
    """Save a draft lead.

    Returns 204 when no contact info is present (nothing to save).
    Returns 202 with lead_id/session_id when contact is available.
    """
    if not payload.has_contact():
        return Response(status_code=204)

    result = await service.process_draft(payload)
    return JSONResponse(status_code=202, content=result.model_dump())
