"""Audit log API (read-only)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models.audit import AuditEvent
from app.schemas.audit import AuditEventResponse

router = APIRouter()


@router.get("/events", response_model=list[AuditEventResponse])
def list_audit_events(
    limit: int = Query(100, ge=1, le=500),
    entity_type: str | None = Query(None, description="Filter by entity type"),
    db: Session = Depends(get_db),
    _user_id: int = Depends(require_auth),
):
    q = db.query(AuditEvent).order_by(AuditEvent.created_at.desc())
    if entity_type:
        q = q.filter(AuditEvent.entity_type == entity_type)
    return q.limit(limit).all()
