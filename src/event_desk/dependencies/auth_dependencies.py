from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.database.database import get_db_session
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.roles_enum import UserRole
from src.event_desk.models.user import User
from src.event_desk.service.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    id: UUID
    email: str
    role: UserRole
    permissions: frozenset[str]


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),  # noqa: B008
    session: AsyncSession = Depends(get_db_session),  # noqa: B008
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header",
        )

    try:
        payload = AuthService.decode_access_token(credentials.credentials)
        user_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        ) from exc

    result = await session.execute(
        select(User)
        .options(
            selectinload(User.role)
            .selectinload(Role.role_permissions)
            .selectinload(RolePermission.permission)
        )
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if (
        user is None
        or not user.is_active
        or user.deleted_at is not None
        or user.role is None
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable",
        )

    return AuthenticatedUser(
        id=user.id,
        email=user.email,
        role=UserRole(user.role.role_type),
        permissions=frozenset(
            role_permission.permission.permission_key
            for role_permission in user.role.role_permissions
        ),
    )

#we want to config allowed rules first and execute the authorization check later, when a request arrives
def require_roles(*allowed_roles: UserRole):
    async def role_dependency(
        current_user: AuthenticatedUser = Depends(get_current_user),  # noqa: B008
    ):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return role_dependency


def require_permissions(*required_permissions: str):
    async def permission_dependency(
        current_user: AuthenticatedUser = Depends(get_current_user),  # noqa: B008
    ) -> AuthenticatedUser:
        if not set(required_permissions).issubset(current_user.permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return permission_dependency


require_events_view_published = require_permissions("events:view_published")
