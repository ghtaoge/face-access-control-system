from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.service import require_roles
from app.core.database import get_db
from app.domain.enums import Role
from app.domain.models import AccessEvent, Admin

router = APIRouter()


@router.get("")
def events(
    result: str | None = None,
    source: str | None = None,
    employee_id: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    _: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN)),
    db: Session = Depends(get_db),
):
    statement = select(AccessEvent)
    if result:
        statement = statement.where(AccessEvent.result == result)
    if source:
        statement = statement.where(AccessEvent.source == source)
    if employee_id:
        statement = statement.where(AccessEvent.employee_id == employee_id)
    if start:
        statement = statement.where(AccessEvent.created_at >= start)
    if end:
        statement = statement.where(AccessEvent.created_at <= end)
    items = db.scalars(statement.order_by(AccessEvent.created_at.desc()).limit(limit)).all()
    return [
        {
            "id": x.id,
            "employee_id": x.employee_id,
            "employee_label": x.employee_label,
            "source": x.source,
            "result": x.result,
            "reason": x.reason,
            "similarity": x.similarity,
            "liveness_score": x.liveness_score,
            "door_id": x.door_id,
            "created_at": x.created_at,
        }
        for x in items
    ]
