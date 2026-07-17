from app.core.config import get_settings
from app.doors.mock import MockDoorController

controller = MockDoorController(get_settings().door_mode)
