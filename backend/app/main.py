import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import access, auth, events, health, people, settings
from app.core.database import SessionLocal, create_schema
from app.core.config import get_settings
from app.core.security import hash_password
from app.domain.enums import Role
from app.domain.models import Admin


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_schema()
    with SessionLocal() as db:
        if not db.scalar(select(Admin).limit(1)):
            bootstrap_password = os.getenv("BOOTSTRAP_PASSWORD")
            if get_settings().environment == "production" and not bootstrap_password:
                raise RuntimeError("BOOTSTRAP_PASSWORD is required for first production startup")
            db.add(
                Admin(
                    username=os.getenv("BOOTSTRAP_ADMIN", "admin").lower(),
                    password_hash=hash_password(bootstrap_password or "ChangeMe123!"),
                    role=Role.SYSTEM_ADMIN,
                )
            )
            db.commit()
    yield


app = FastAPI(title="Local Face Access Control", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router, prefix="/api/health", tags=["health"])
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(people.router, prefix="/api/people", tags=["people"])
app.include_router(access.router, prefix="/api/access", tags=["access"])
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])
