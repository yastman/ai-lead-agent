"""Lead endpoints: POST /leads, POST /leads/draft, and /api/* compat routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Response
from fastapi.responses import JSONResponse

from backend.app.schemas import (
    DraftLeadRequest,
    LeadAcceptedResponse,
    LeadRequest,
)
from backend.app.security import require_api_key
from backend.app.services.lead_processing import LeadProcessingService

router = APIRouter()


def _get_service() -> LeadProcessingService:
    from backend.app.main import get_lead_service
    return get_lead_service()


@router.post(
    "/leads",
    response_model=LeadAcceptedResponse,
    status_code=202,
    summary="Submit a lead",
)
async def submit_lead(
    payload: LeadRequest,
    background_tasks: BackgroundTasks,
    _key: str = Depends(require_api_key),
    service: LeadProcessingService = Depends(_get_service),
) -> LeadAcceptedResponse | JSONResponse:
    """Accept lead instantly, run AI + Sheets + Telegram in background."""
    if not payload.has_contact():
        return JSONResponse(
            status_code=422,
            content={"detail": "Вкажіть телефон або email для відправки заявки."},
        )
    lead_id = str(uuid.uuid4())
    background_tasks.add_task(service.process_lead_background, lead_id, payload)
    return LeadAcceptedResponse(lead_id=lead_id)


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
    service: LeadProcessingService = Depends(_get_service),
) -> Response:
    """Save a draft lead.

    Returns 204 when no contact info is present (nothing to save).
    Returns 202 with lead_id/session_id when contact is available.
    """
    if not payload.has_contact():
        return Response(status_code=204)

    result = await service.process_draft(payload)
    return JSONResponse(status_code=202, content=result.model_dump())
