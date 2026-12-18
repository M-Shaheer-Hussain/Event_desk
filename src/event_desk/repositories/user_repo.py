from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.models.refresh_token import RefreshToken
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.roles_enum import UserRole
from src.event_desk.models.user import User


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email: str):
        stmt = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.role_permissions)
                .selectinload(RolePermission.permission)
            )
            .where(User.email == email)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: UUID):
        stmt = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.role_permissions)
                .selectinload(RolePermission.permission)
            )
            .where(User.id == user_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_id_for_update(self, user_id: UUID):
        stmt = select(User).where(User.id == user_id).with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    def add_user(self, user: User):
        self.session.add(user)
        return user

    def add_refresh_token(self, token: RefreshToken):
        self.session.add(token)
        return token

    async def get_refresh_token_for_update(self, token_hash: str):
        stmt = (select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke_token_family(self, family_id: UUID, revoked_at: datetime) -> int:
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
            .returning(RefreshToken.id)
        )
        result = await self.session.execute(stmt)
        return len(result.all())

    async def get_role_by_type(self, role: UserRole) -> Role | None:
        stmt = (
            select(Role)
            .options(
                selectinload(Role.role_permissions).selectinload(
                    RolePermission.permission
                )
            )
            .where(Role.role_type == role.value)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_users(
        self,
        include_deleted: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        filters = []
        if not include_deleted:
            filters.append(User.deleted_at.is_(None))

        total = await self.session.scalar(
            select(func.count(User.id)).where(*filters)
        )
        stmt = (
            select(User)
            .options(selectinload(User.role))
            .where(*filters)
            .order_by(User.created_at, User.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), int(total or 0)

    async def count_admins(self):
        stmt = (
            select(func.count())
            .select_from(User)
            .join(User.role)
            .where(Role.role_type == UserRole.ADMIN.value)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def count_active_admins(self):
        stmt = (
            select(func.count())
            .select_from(User)
            .join(User.role)
            .where(
                Role.role_type == UserRole.ADMIN.value,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()
