from fastapi import APIRouter

from app.doors.factory import controller

router = APIRouter()


@router.get("/live")
def live():
    return {"status": "alive"}


@router.get("/ready")
def ready():
    door = controller.health()
    return {
        "status": "ready" if door == "ready" else "degraded",
        "components": {
            "database": "ready",
            "camera": "unconfigured",
            "recognition": "unconfigured",
            "liveness": "unconfigured",
            "door": door,
        },
    }
