from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import append_audit
from app.auth.service import require_roles
from app.core.database import get_db
from app.domain.enums import Role
from app.domain.models import AccessEvent, Admin, Employee, FaceTemplate

router = APIRouter()


class EmployeeBody(BaseModel):
    employee_no: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    department: str = Field(default="", max_length=120)
    active: bool = True
    valid_until: datetime | None = None


def view(item: Employee) -> dict:
    return {
        "id": item.id,
        "employee_no": item.employee_no,
        "name": item.name,
        "department": item.department,
        "active": item.active,
        "valid_until": item.valid_until,
    }


@router.get("")
def list_people(
    _: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN)), db: Session = Depends(get_db)
):
    return [view(x) for x in db.scalars(select(Employee).order_by(Employee.created_at.desc())).all()]


@router.post("", status_code=201)
def create_person(
    body: EmployeeBody,
    admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN)),
    db: Session = Depends(get_db),
):
    item = Employee(**body.model_dump())
    db.add(item)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "employee number already exists")
    append_audit(db, admin.id, "employee_created", "employee", item.id)
    db.commit()
    return view(item)


@router.patch("/{person_id}")
def update_person(
    person_id: str,
    body: EmployeeBody,
    admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN, Role.ACCESS_ADMIN)),
    db: Session = Depends(get_db),
):
    item = db.get(Employee, person_id)
    if not item:
        raise HTTPException(404, "employee not found")
    for key, value in body.model_dump().items():
        setattr(item, key, value)
    append_audit(db, admin.id, "employee_updated", "employee", item.id)
    db.commit()
    return view(item)


@router.delete("/{person_id}", status_code=204)
def delete_person(
    person_id: str, admin: Admin = Depends(require_roles(Role.SYSTEM_ADMIN)), db: Session = Depends(get_db)
):
    item = db.get(Employee, person_id)
    if not item:
        raise HTTPException(404, "employee not found")
    for template in db.scalars(select(FaceTemplate).where(FaceTemplate.employee_id == person_id)).all():
        db.delete(template)
    for event in db.scalars(select(AccessEvent).where(AccessEvent.employee_id == person_id)).all():
        event.employee_id = None
        event.employee_label = "deleted employee"
    append_audit(db, admin.id, "employee_deleted", "employee", person_id)
    db.delete(item)
    db.commit()
