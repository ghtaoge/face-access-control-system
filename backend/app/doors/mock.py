from app.doors.interfaces import UnlockCommand, UnlockResult


class MockDoorController:
    def __init__(self, mode: str = "success"):
        self.mode = mode
        self._results: dict[str, UnlockResult] = {}

    def health(self) -> str:
        return "offline" if self.mode == "offline" else "ready"

    def unlock(self, command: UnlockCommand) -> UnlockResult:
        if command.idempotency_key in self._results:
            return self._results[command.idempotency_key]
        status = {"success": "opened", "reject": "rejected", "timeout": "timeout", "offline": "offline"}[
            self.mode
        ]
        result = UnlockResult(status == "opened", status)  # type: ignore[arg-type]
        self._results[command.idempotency_key] = result
        return result
