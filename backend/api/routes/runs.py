"""Run history, run detail, and cooperative session cancellation endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.dependencies import get_agent_service, get_session_manager, require_rest_auth
from backend.core.exceptions import SessionNotFoundError, ValidationError
from backend.models.api_schemas import CancelResponse, RunListResponse
from backend.models.run import RunDetail
from backend.services.agent_service import AgentService
from backend.services.session_manager import SessionManager

router = APIRouter(prefix="/api", tags=["runs"])


@router.get("/runs", response_model=RunListResponse)
def list_runs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: Optional[str] = Query(default=None),
    _user: str = Depends(require_rest_auth),
    service: AgentService = Depends(get_agent_service),
) -> RunListResponse:
    total, items = service.list_runs(limit=limit, offset=offset, status=status)
    return RunListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/runs/{run_id}", response_model=RunDetail)
def get_run(
    run_id: str,
    _user: str = Depends(require_rest_auth),
    service: AgentService = Depends(get_agent_service),
) -> RunDetail:
    try:
        return service.get_run_detail(run_id)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc


@router.post("/runs/{session_id}/cancel", response_model=CancelResponse)
def cancel_run(
    session_id: str,
    user: str = Depends(require_rest_auth),
    session_manager: SessionManager = Depends(get_session_manager),
) -> CancelResponse:
    try:
        sess = session_manager.get_session(session_id)
        if sess.info.owner_id != user and user != "dev-user":
            raise HTTPException(status_code=403, detail="Not authorized to cancel this session.")
        session_manager.cancel_session(session_id)
        return CancelResponse(
            session_id=session_id,
            status=sess.info.status.value,
            message="Cancellation requested.",
        )
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=exc.message) from exc
