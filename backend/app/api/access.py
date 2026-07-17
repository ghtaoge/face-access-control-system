from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.audit.service import append_audit
from app.auth.service import require_roles
from app.core.database import get_db
from app.domain.enums import AccessResult, EventSource, Role
from app.domain.models import AccessEvent, Admin, Employee
from app.doors.factory import controller
from app.doors.interfaces import UnlockCommand

router = APIRouter()


class RemoteUnlockBody(BaseModel):
    door_id: str = "main-door"
    reason: str = Field(min_length=5, max_length=200)


class RecognitionBody(BaseModel):
    employee_id: str | None = None
    similarity: float | None = Field(default=None, ge=-1, le=1)
    liveness_passed: bool
    liveness_score: float | None = None


@router.post("/remote-unlock")
def remote_unlock(
    body: RemoteUnlockBody,
    admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN)),
    db: Session = Depends(get_db),
):
    event = AccessEvent(
        source=EventSource.REMOTE,
        result=AccessResult.DENIED,
        reason=body.reason,
        door_id=body.door_id,
        employee_label=f"remote by {admin.username}",
    )
    db.add(event)
    db.flush()
    result = controller.unlock(UnlockCommand(event.id, body.door_id))
    event.result = AccessResult.GRANTED if result.confirmed else AccessResult.UNLOCK_FAILED
    append_audit(
        db, admin.id, "remote_unlock", "door", body.door_id, {"reason": body.reason, "status": result.status}
    )
    db.commit()
    return {"event_id": event.id, "confirmed": result.confirmed, "status": result.status}


@router.post("/recognition")
def recognition(body: RecognitionBody, db: Session = Depends(get_db)):
    if not body.liveness_passed:
        event = AccessEvent(
            source=EventSource.FACE, result=AccessResult.LIVENESS_FAILED, liveness_score=body.liveness_score
        )
        db.add(event)
        db.commit()
        return {"result": event.result, "opened": False}
    employee = db.get(Employee, body.employee_id) if body.employee_id else None
    now = datetime.now(timezone.utc)
    valid_until = (
        employee.valid_until.replace(tzinfo=timezone.utc)
        if employee and employee.valid_until and employee.valid_until.tzinfo is None
        else (employee.valid_until if employee else None)
    )
    allowed = bool(employee and employee.active and (not valid_until or valid_until >= now))
    event = AccessEvent(
        employee_id=employee.id if employee else None,
        employee_label=employee.name if employee else "",
        source=EventSource.FACE,
        result=AccessResult.DENIED if employee else AccessResult.UNKNOWN,
        similarity=body.similarity,
        liveness_score=body.liveness_score,
    )
    db.add(event)
    db.flush()
    opened = False
    if allowed:
        result = controller.unlock(UnlockCommand(event.id, event.door_id))
        opened = result.confirmed
        event.result = AccessResult.GRANTED if opened else AccessResult.UNLOCK_FAILED
    db.commit()
    return {"event_id": event.id, "result": event.result, "opened": opened}
