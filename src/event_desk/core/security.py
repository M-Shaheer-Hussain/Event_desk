import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from src.event_desk.core.config import settings

password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$6ljIrQd3EM2nJozZDcfskg$"
    "FenAikH24MhGaq85IzqlJZGqaBxbJKRKwfjXYH9MioU"
)

async def hash_password(plain_password: str) -> str:
    return await asyncio.to_thread(password_hasher.hash, plain_password)

async def verify_password(plain_password: str, hashed_password: str) -> bool:
    return await asyncio.to_thread(
        password_hasher.verify, plain_password, hashed_password
    )

def create_access_token(user_id: UUID, email: str) -> tuple[str, int]:
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire_at = datetime.now(UTC) + expires_delta
    payload = {
        "sub": str(user_id),
        "email": email,
        "type": "access",
        "exp": expire_at,
        "iat": datetime.now(UTC),
    }
    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, int(expires_delta.total_seconds())

def decode_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
    if (
        payload.get("type") != "access"
        or not isinstance(payload.get("sub"), str)
        or not isinstance(payload.get("email"), str)
    ):
        raise jwt.InvalidTokenError("Invalid access token claims")
    return payload

def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

def generate_refresh_token() -> tuple[str, str, datetime]:
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_refresh_token(raw_token)
    expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return raw_token, token_hash, expires_at


