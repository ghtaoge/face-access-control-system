from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.audit.service import append_audit
from app.auth.service import require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.domain.enums import Role
from app.domain.models import Admin

router = APIRouter()
runtime = {
    "liveness_enabled": get_settings().liveness_enabled,
    "recognition_threshold": get_settings().recognition_threshold,
    "capture_retention_days": get_settings().capture_retention_days,
}


class SecuritySettings(BaseModel):
    liveness_enabled: bool
    recognition_threshold: float = Field(gt=0, lt=1)


class RetentionSettings(BaseModel):
    capture_retention_days: int = Field(ge=1, le=30)


@router.get("")
def read_settings(_: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN))):
    return runtime


@router.patch("/security")
def security(
    body: SecuritySettings,
    admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN)),
    db: Session = Depends(get_db),
):
    before = runtime.copy()
    runtime.update(body.model_dump())
    append_audit(
        db,
        admin.id,
        "security_settings_changed",
        "settings",
        details={"before": before, "after": runtime.copy()},
    )
    db.commit()
    return runtime


@router.patch("/retention")
def retention(
    body: RetentionSettings,
    admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN)),
    db: Session = Depends(get_db),
):
    before = runtime.copy()
    runtime.update(body.model_dump())
    append_audit(
        db,
        admin.id,
        "retention_settings_changed",
        "settings",
        details={"before": before, "after": runtime.copy()},
    )
    db.commit()
    return runtime
