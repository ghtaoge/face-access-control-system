from enum import StrEnum


class Role(StrEnum):
    SYSTEM_ADMIN = "system_admin"
    ACCESS_ADMIN = "access_admin"


class AccessResult(StrEnum):
    GRANTED = "granted"
    DENIED = "denied"
    LIVENESS_FAILED = "liveness_failed"
    UNKNOWN = "unknown"
    UNLOCK_FAILED = "unlock_failed"


class EventSource(StrEnum):
    FACE = "face"
    REMOTE = "remote"
