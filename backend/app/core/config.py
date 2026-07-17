from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./data/access.db"
    session_secret: str = Field(default="development-only-secret-change-me", min_length=24)
    data_key: str = ""
    media_root: Path = Path("./data/media")
    liveness_enabled: bool = True
    capture_retention_days: int = Field(default=30, ge=1, le=30)
    recognition_threshold: float = Field(default=0.55, gt=0, lt=1)
    door_mode: Literal["success", "reject", "timeout", "offline"] = "success"
    camera_source: str = "0"

    @model_validator(mode="after")
    def production_is_fail_closed(self):
        if self.environment == "production" and not self.liveness_enabled:
            raise ValueError("production requires liveness detection")
        if self.environment == "production" and not self.data_key:
            raise ValueError("production requires DATA_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
