from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import token_hash
from app.domain.models import Admin, LoginSession


def current_admin(access_session: str | None = Cookie(default=None), db: Session = Depends(get_db)) -> Admin:
    if not access_session:
        raise HTTPException(401, "authentication required")
    record = db.scalar(select(LoginSession).where(LoginSession.token_hash == token_hash(access_session)))
    now = datetime.now(timezone.utc)
    if not record or record.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(401, "session expired")
    admin = db.get(Admin, record.admin_id)
    if not admin or not admin.active:
        raise HTTPException(401, "account disabled")
    return admin


def require_roles(*roles: str):
    def dependency(admin: Admin = Depends(current_admin)) -> Admin:
        if admin.role not in roles:
            raise HTTPException(403, "insufficient permission")
        return admin

    return dependency


def session_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)
