from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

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
    TRUST_PROXY_HEADERS: bool = False
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    AUTH_LOGIN_IP_LIMIT: int = 15
    AUTH_LOGIN_EMAIL_LIMIT: int = 5
    AUTH_REGISTER_IP_LIMIT: int = 10
    AUTH_REGISTER_EMAIL_LIMIT: int = 3
    AUTH_REFRESH_IP_LIMIT: int = 30
    AUTH_REFRESH_TOKEN_LIMIT: int = 10


settings = Settings()  # pyright: ignore[reportCallIssue]

