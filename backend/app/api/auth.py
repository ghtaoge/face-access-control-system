from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import append_audit
from app.auth.service import current_admin, session_expiry
from app.core.database import get_db
from app.core.config import get_settings
from app.core.security import new_session_token, token_hash, verify_password
from app.domain.models import Admin, LoginSession

router = APIRouter()


class LoginBody(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=200)


@router.post("/login")
def login(body: LoginBody, response: Response, db: Session = Depends(get_db)):
    admin = db.scalar(select(Admin).where(Admin.username == body.username.strip().lower()))
    if not admin or not admin.active or not verify_password(admin.password_hash, body.password):
        append_audit(db, None, "login_failed", "admin", details={"username": body.username.strip().lower()})
        db.commit()
        raise HTTPException(401, "invalid credentials")
    token = new_session_token()
    db.add(LoginSession(admin_id=admin.id, token_hash=token_hash(token), expires_at=session_expiry()))
    append_audit(db, admin.id, "login", "admin", admin.id)
    db.commit()
    response.set_cookie(
        "access_session",
        token,
        httponly=True,
        samesite="strict",
        secure=get_settings().environment == "production",
        max_age=28800,
    )
    return {"id": admin.id, "username": admin.username, "role": admin.role}


@router.get("/me")
def me(admin: Admin = Depends(current_admin)):
    return {"id": admin.id, "username": admin.username, "role": admin.role}


@router.post("/logout", status_code=204)
def logout(response: Response, admin: Admin = Depends(current_admin), db: Session = Depends(get_db)):
    append_audit(db, admin.id, "logout", "admin", admin.id)
    db.commit()
    response.delete_cookie("access_session")
