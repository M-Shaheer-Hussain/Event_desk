from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.models.category import Category
from src.event_desk.models.event import Event


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, category_id: UUID) -> Category | None:
        result = await self.session.scalars(
            select(Category).where(Category.id == category_id)
        )
        return result.one_or_none()

    async def get_active_by_id(
        self, category_id: UUID, for_update: bool = False
    ) -> Category | None:
        query = select(Category).where(
            Category.id == category_id,
            Category.deleted_at.is_(None),
        )
        if for_update:
            query = query.with_for_update()
        result = await self.session.scalars(query)
        return result.one_or_none()

    async def has_active_events(self, category_id: UUID) -> bool:
        result = await self.session.scalar(
            select(
                exists().where(
                    Event.deleted_at.is_(None),
                    Event.categories.any(Category.id == category_id),
                )
            )
        )
        return bool(result)

    async def get_by_name(self, name: str) -> Category | None:
        result = await self.session.scalars(
            select(Category).where(func.lower(Category.name) == name.casefold())
        )
        return result.one_or_none()

    async def list_categories(self, include_deleted: bool = False) -> list[Category]:
        query = select(Category).order_by(func.lower(Category.name))
        if not include_deleted:
            query = query.where(Category.deleted_at.is_(None))
        result = await self.session.scalars(query)
        return list(result.all())