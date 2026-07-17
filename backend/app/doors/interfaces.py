from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class UnlockCommand:
    idempotency_key: str
    door_id: str


@dataclass(frozen=True)
class UnlockResult:
    confirmed: bool
    status: Literal["opened", "rejected", "timeout", "offline"]


class DoorController(Protocol):
    def health(self) -> str: ...
    def unlock(self, command: UnlockCommand) -> UnlockResult: ...
