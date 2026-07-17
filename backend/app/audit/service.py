import json

from sqlalchemy.orm import Session

from app.domain.models import AuditEvent


def append_audit(
    db: Session,
    actor_id: str | None,
    action: str,
    target_type: str,
    target_id: str = "",
    details: dict | None = None,
) -> AuditEvent:
    safe = {
        k: v
        for k, v in (details or {}).items()
        if k.lower() not in {"password", "token", "secret", "embedding"}
    }
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=json.dumps(safe, ensure_ascii=False),
    )
    db.add(event)
    return event
