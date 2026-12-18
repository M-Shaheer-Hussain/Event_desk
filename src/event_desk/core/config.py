from datetime import timedelta
from pathlib import Path
from typing import Annotated, ClassVar

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    REFRESH_TOKEN_EXPIRE_DAYS: int
    DB_POOL_SIZE: int
    DB_MAX_OVERFLOW: int
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str
    CORS_ORIGINS: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    WS_MAX_CONNECTIONS_PER_EVENT: int = 200
    WS_MAX_CONNECTIONS_PER_USER: int = 10
    TRUST_PROXY_HEADERS: bool = False
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    AUTH_LOGIN_IP_LIMIT: int = 15
    AUTH_LOGIN_EMAIL_LIMIT: int = 5
    AUTH_REGISTER_IP_LIMIT: int = 10
    AUTH_REGISTER_EMAIL_LIMIT: int = 3
    AUTH_REFRESH_IP_LIMIT: int = 30
    AUTH_REFRESH_TOKEN_LIMIT: int = 10
    WS_AUTH_TIMEOUT_SECONDS: ClassVar[int] = 10
    DUMMY_PASSWORD_HASH: ClassVar[str] = "$argon2id$v=19$m=65536,t=3,p=4$6ljIrQd3EM2nJozZDcfskg$FenAikH24MhGaq85IzqlJZGqaBxbJKRKwfjXYH9MioU"
    DEFAULT_NOTIFICATION_BATCH_SIZE: ClassVar[int] = 500
    REMINDER_LEAD_TIME: ClassVar[timedelta] = timedelta(hours=24)
    JOB_INTERVAL_SECONDS: ClassVar[int] = 60
    APP_TITLE:str = "Event Desk API"
    APP_VERSION:str = "0.1.0"



    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                import json

                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list")
                return [str(item).strip().rstrip("/") for item in parsed if str(item).strip()]
            return [item.strip().rstrip("/") for item in stripped.split(",") if item.strip()]
        return [str(item).strip().rstrip("/") for item in value if str(item).strip()]


settings = Settings()  # pyright: ignore[reportCallIssue]

