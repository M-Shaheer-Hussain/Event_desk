import asyncio
import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi import HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.core.config import settings
from src.event_desk.models.refresh_token import RefreshToken
from src.event_desk.models.roles_enum import ROLE_PERMISSION_KEYS
from src.event_desk.models.user import User
from src.event_desk.repositories.user_repo import AuthRepository
from src.event_desk.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from src.event_desk.service.audit_log_service import record_audit

logger = logging.getLogger(__name__)
password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$6ljIrQd3EM2nJozZDcfskg$FenAikH24MhGaq85IzqlJZGqaBxbJKRKwfjXYH9MioU"


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = AuthRepository(session)

    @staticmethod
    def validate_bootstrap_password(password: str) -> None:
        requirements = (
            len(password) >= 8,
            any(char.islower() for char in password),
            any(char.isupper() for char in password),
            any(char.isdigit() for char in password),
            any(not char.isalnum() and not char.isspace() for char in password),
        )
        if not all(requirements):
            raise RuntimeError(
                "ADMIN_PASSWORD must be at least 8 characters and include lowercase, "
                "uppercase, numeric, and special characters."
            )

    @staticmethod
    async def hash_password(plain_password: str) -> str:
        return await asyncio.to_thread(password_hasher.hash, plain_password)

    @staticmethod
    async def verify_password(plain_password: str, hashed_password: str) -> bool:
        return await asyncio.to_thread(password_hasher.verify, plain_password, hashed_password)

    @staticmethod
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

    @staticmethod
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

    @staticmethod
    def hash_refresh_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @staticmethod
    def generate_refresh_token() -> tuple[str, str, datetime]:
        raw_token = secrets.token_urlsafe(32)
        token_hash = AuthService.hash_refresh_token(raw_token)
        expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        return raw_token, token_hash, expires_at

    async def register_user(self, payload: RegisterRequest):
        hashed_password = await self.hash_password(payload.password)
        user = User(
            full_name=payload.full_name,
            email=payload.email,
            hashed_password=hashed_password,
        )

        try:
            async with self.session.begin():
                existing = await self.repo.get_user_by_email(payload.email)
                if existing is not None:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="An account with this email already exists",
                    )

                role = await self.repo.get_role_by_type(payload.role)
                if role is None or len(role.role_permissions) < len(
                    ROLE_PERMISSION_KEYS[payload.role]
                ):
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Role permissions are not initialized",
                    )

                user.role = role
                self.repo.add_user(user)
        except IntegrityError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            ) from exc

        return user

    async def login_user(self, payload: LoginRequest):
        async with self.session.begin():
            user = await self.repo.get_user_by_email(payload.email)
            password_hash = (
                user.hashed_password if user is not None else DUMMY_PASSWORD_HASH
            )
            is_valid = await self.verify_password(payload.password, password_hash)

            if user is None or not is_valid:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid Username or Password",
                )

            if not user.is_active or user.deleted_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User account is inactive or unavailable",
                )

            access_token, expires_in = self.create_access_token(user.id, user.email)
            raw_refresh, token_hash, refresh_expires_at = self.generate_refresh_token()

            self.repo.add_refresh_token(
                RefreshToken(
                    user_id=user.id,
                    family_id=uuid4(),
                    token_hash=token_hash,
                    expires_at=refresh_expires_at,
                )
            )

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=expires_in,
        )

    async def refresh_session(self, raw_refresh_token: str):
        incoming_hash = self.hash_refresh_token(raw_refresh_token)
        now = datetime.now(UTC)
        reuse_detected = False
        reused_user_id: UUID | None = None
        reused_family_id: UUID | None = None
        revoked_count = 0

        async with self.session.begin():
            stored_token = await self.repo.get_refresh_token_for_update(incoming_hash)
            if stored_token is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired refresh token",
                )

            if stored_token.revoked_at is not None:
                revoked_count = await self.repo.revoke_token_family(
                    stored_token.family_id, now
                )
                record_audit(
                    self.session,
                    None,
                    "auth.refresh_token_reused",
                    "refresh_token",
                    stored_token.id,
                    {
                        "user_id": str(stored_token.user_id),
                        "family_id": str(stored_token.family_id),
                        "revoked_family_tokens": revoked_count,
                    },
                )
                reuse_detected = True
                reused_user_id = stored_token.user_id
                reused_family_id = stored_token.family_id
            else:
                if stored_token.expires_at <= now:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid or expired refresh token",
                    )

                user = await self.repo.get_user_by_id(stored_token.user_id)
                if user is None or not user.is_active or user.deleted_at is not None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="User account is inactive or unavailable",
                    )

                stored_token.revoked_at = now
                access_token, expires_in = self.create_access_token(user.id, user.email)
                new_raw_refresh, new_hash, new_expires_at = self.generate_refresh_token()
                self.repo.add_refresh_token(
                    RefreshToken(
                        user_id=user.id,
                        family_id=stored_token.family_id,
                        token_hash=new_hash,
                        expires_at=new_expires_at,
                    )
                )

        if reuse_detected:
            logger.warning(
                "Refresh token reuse detected for user %s family %s; revoked %d active token(s)",
                reused_user_id,
                reused_family_id,
                revoked_count,
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_raw_refresh,
            expires_in=expires_in,
        )

    async def logout_user(self, raw_refresh_token: str):
        incoming_hash = self.hash_refresh_token(raw_refresh_token)
        now = datetime.now(UTC)

        async with self.session.begin():
            stored_token = await self.repo.get_refresh_token_for_update(incoming_hash)
            if stored_token is not None and stored_token.revoked_at is None:
                stored_token.revoked_at = now
