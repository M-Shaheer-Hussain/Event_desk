from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from src.event_desk.models.refresh_token import RefreshToken
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.roles_enum import ROLE_PERMISSION_KEYS
from src.event_desk.models.user import User
from src.event_desk.repositories.user_repo import AuthRepository
from src.event_desk.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = AuthRepository(session)

    async def register_user(self, payload: RegisterRequest):
        hashed_password = await hash_password(payload.password)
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

                permissions = await self.repo.get_permissions_for_role(payload.role)
                if len(permissions) != len(ROLE_PERMISSION_KEYS[payload.role]):
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Role permissions are not initialized",
                    )

                user.role = Role(
                    role_type=payload.role.value,
                    role_permissions=[
                        RolePermission(permission=permission)
                        for permission in permissions
                    ],
                )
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

        if user is None or not user.is_active or user.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        if not await verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        async with self.session.begin():
            current_user = await self.repo.get_user_by_id_for_update(user.id)
            if (
                current_user is None
                or not current_user.is_active
                or current_user.deleted_at is not None
                or current_user.hashed_password != user.hashed_password
            ):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid username or password",
                )

            access_token, expires_in = create_access_token(
                current_user.id, current_user.email
            )
            raw_refresh, token_hash, refresh_expires_at = generate_refresh_token()
            self.repo.add_refresh_token(
                RefreshToken(
                    user_id=current_user.id,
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
        incoming_hash = hash_refresh_token(raw_refresh_token)
        now = datetime.now(UTC)

        async with self.session.begin():
            stored_token = await self.repo.get_refresh_token_for_update(incoming_hash)
            if (
                stored_token is None
                or stored_token.revoked_at is not None
                or stored_token.expires_at <= now
            ):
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
            access_token, expires_in = create_access_token(user.id, user.email)
            new_raw_refresh, new_hash, new_expires_at = generate_refresh_token()
            self.repo.add_refresh_token(
                RefreshToken(
                    user_id=user.id,
                    token_hash=new_hash,
                    expires_at=new_expires_at,
                )
            )

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_raw_refresh,
            expires_in=expires_in,
        )

    async def logout_user(self, raw_refresh_token: str):
        incoming_hash = hash_refresh_token(raw_refresh_token)
        now = datetime.now(UTC)

        async with self.session.begin():
            stored_token = await self.repo.get_refresh_token_for_update(incoming_hash)
            if stored_token is not None and stored_token.revoked_at is None:
                stored_token.revoked_at = now
