from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.core.security import hash_password, verify_password
from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.refresh_token import RefreshToken
from src.event_desk.models.roles_enum import UserRole
from src.event_desk.repositories.user_repo import AuthRepository
from src.event_desk.schemas.users import (
    PasswordChangeRequest,
    ProfileUpdateRequest,
    UserRoleUpdateRequest,
    UserStatusUpdateRequest,
)
from src.event_desk.service.audit_log_service import record_audit


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = AuthRepository(session)

    async def get_profile(self, current_user: AuthenticatedUser):
        user = await self.repo.get_user_by_id(current_user.id)
        if user is None or not user.is_active or user.deleted_at is not None:
            raise self._account_unavailable()
        return user

    async def update_profile(self, current_user: AuthenticatedUser, payload: ProfileUpdateRequest):
        user = await self.get_profile(current_user)
        changes: dict[str, dict[str, str]] = {}
        if payload.full_name is not None and payload.full_name != user.full_name:
            changes["full_name"] = {"old": user.full_name, "new": payload.full_name}
            user.full_name = payload.full_name
        if payload.email is not None:
            new_email = str(payload.email)
            if new_email != user.email:
                changes["email"] = {"old": user.email, "new": new_email}
                user.email = new_email

        if changes:
            record_audit(
                self.session,
                current_user,
                "user.profile_updated",
                "user",
                user.id,
                {"changes": changes},
            )

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            ) from exc
        return user

    async def change_password(self, current_user: AuthenticatedUser, payload: PasswordChangeRequest):
        user = await self.get_profile(current_user)
        if not await verify_password(payload.current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )

        user.hashed_password = await hash_password(payload.new_password)
        await self._revoke_refresh_tokens(user.id)
        record_audit(
            self.session,
            current_user,
            "user.password_changed",
            "user",
            user.id,
            {"target_email": user.email},
        )
        await self.session.commit()

    async def list_users(
        self,
        include_deleted: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        users, total = await self.repo.list_users(
            include_deleted=include_deleted,
            page=page,
            page_size=page_size,
        )
        return {
            "items": users,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def update_role(self,current_user: AuthenticatedUser,user_id: UUID,payload: UserRoleUpdateRequest):
        user = await self._get_user_or_404(user_id)
        previous_role = user.role.role_type if user.role is not None else None
        if (
            payload.role == UserRole.ADMIN
            and (user.role is None or user.role.role_type != UserRole.ADMIN.value)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The system already has its only admin account",
            )
        if user.id == current_user.id and payload.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot remove your own admin role",
            )
        if (
            user.role is not None
            and user.role.role_type == UserRole.ADMIN.value
            and payload.role != UserRole.ADMIN
            and user.is_active
            and user.deleted_at is None
        ):
            await self._ensure_another_active_admin_exists()

        role = await self.repo.get_role_by_type(payload.role)
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Role definition is not initialized",
            )
        user.role = role
        if previous_role != payload.role.value:
            await self._revoke_refresh_tokens(user.id)
            record_audit(
                self.session,
                current_user,
                "user.role_changed",
                "user",
                user.id,
                {
                    "target_email": user.email,
                    "previous_role": previous_role,
                    "new_role": payload.role.value,
                },
            )
        await self.session.commit()
        return user

    async def update_status(self,current_user: AuthenticatedUser,user_id: UUID,payload: UserStatusUpdateRequest):
        user = await self._get_user_or_404(user_id)
        previous_is_active = user.is_active
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot deactivate your own account",
            )
        if user.deleted_at is not None and payload.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Restore the user before activating the account",
            )
        if (
            user.role is not None
            and user.role.role_type == UserRole.ADMIN.value
            and user.is_active
            and not payload.is_active
            and user.deleted_at is None
        ):
            await self._ensure_another_active_admin_exists()

        user.is_active = payload.is_active
        if not payload.is_active:
            await self._revoke_refresh_tokens(user.id)
        if previous_is_active != payload.is_active:
            record_audit(
                self.session,
                current_user,
                "user.status_changed",
                "user",
                user.id,
                {
                    "target_email": user.email,
                    "previous_is_active": previous_is_active,
                    "is_active": payload.is_active,
                },
            )
        await self.session.commit()
        return user

    async def soft_delete_user(self, current_user: AuthenticatedUser, user_id: UUID):
        user = await self._get_user_or_404(user_id)
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot delete your own admin account",
            )
        if (
            user.role is not None
            and user.role.role_type == UserRole.ADMIN.value
            and user.is_active
            and user.deleted_at is None
        ):
            await self._ensure_another_active_admin_exists()

        user.deleted_at = datetime.now(UTC)
        user.is_active = False
        await self._revoke_refresh_tokens(user.id)
        record_audit(
            self.session,
            current_user,
            "user.deleted",
            "user",
            user.id,
            {"target_email": user.email},
        )
        await self.session.commit()

    async def restore_user(self, current_user: AuthenticatedUser, user_id: UUID):
        user = await self._get_user_or_404(user_id)
        if user.deleted_at is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User is not deleted",
            )
        user.deleted_at = None
        user.is_active = True
        record_audit(
            self.session,
            current_user,
            "user.restored",
            "user",
            user.id,
            {"target_email": user.email},
        )
        await self.session.commit()
        return user

    async def _get_user_or_404(self, user_id: UUID):
        user = await self.repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
        return user

    async def _ensure_another_active_admin_exists(self):
        if await self.repo.count_active_admins() <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The last active admin cannot be demoted or deactivated",
            )

    async def _revoke_refresh_tokens(self, user_id: UUID):
        await self.session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )

    @staticmethod
    def _account_unavailable():
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable",
        )
