from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.models.category import Category
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.tag import Tag


class EventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(
        self,
        event_id: UUID,
        include_deleted: bool = False,
        for_update: bool = False,
    ):
        query = (
            select(Event)
            .options(selectinload(Event.categories), selectinload(Event.tags))
            .where(Event.id == event_id)
        )
        if not include_deleted:
            query = query.where(Event.deleted_at.is_(None))
        if for_update:
            query = query.with_for_update()
        result = await self.session.scalars(query)
        return result.one_or_none()

    async def get_published_by_id(
        self, event_id: UUID, *, load_details: bool = True
    ) -> Event | None:
        query = select(Event).where(
            Event.id == event_id,
            Event.status == EventStatus.PUBLISHED,
            Event.deleted_at.is_(None),
        )
        if load_details:
            query = query.options(
                selectinload(Event.categories), selectinload(Event.tags)
            )
        result = await self.session.scalars(query)
        return result.one_or_none()

    async def get_public_events(
        self,
        page: int,
        page_size: int,
        category_id: UUID | None,
        starts_after: datetime | None,
        starts_before: datetime | None,
        tag: str | None,
        sort_by: str,
        sort_order: str,
    ) -> tuple[list[Event], int]:
        filters = [
            Event.status == EventStatus.PUBLISHED,
            Event.deleted_at.is_(None),
        ]
        if category_id is not None:
            filters.append(Event.categories.any(Category.id == category_id))
        if starts_after is not None:
            filters.append(Event.starts_at >= starts_after)
        if starts_before is not None:
            filters.append(Event.starts_at <= starts_before)
        if tag is not None:
            filters.append(Event.tags.any(func.lower(Tag.name) == tag.strip().lower()))

        total = await self.session.scalar(
            select(func.count(Event.id)).where(*filters)
        )

        sort_column = Event.starts_at if sort_by.strip().lower() == "date" else Event.ticket_price
        ordering = sort_column.asc() if sort_order == "asc" else sort_column.desc()
        query = (
            select(Event)
            .options(selectinload(Event.categories), selectinload(Event.tags))
            .where(*filters)
            .order_by(ordering, Event.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.scalars(query)
        return list(result.unique().all()), int(total or 0)

    async def list_for_organizer(
        self, organizer_id: UUID, page: int = 1, page_size: int = 20
    ) -> tuple[list[Event], int]:
        filters = [
            Event.organizer_id == organizer_id,
            Event.deleted_at.is_(None),
        ]
        return await self._list_paginated(filters, page, page_size)

    async def list_all_active(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[Event], int]:
        filters = [Event.deleted_at.is_(None)]
        return await self._list_paginated(filters, page, page_size)

    async def _list_paginated(
        self, filters: list, page: int, page_size: int
    ) -> tuple[list[Event], int]:
        total = await self.session.scalar(
            select(func.count(Event.id)).where(*filters)
        )
        result = await self.session.scalars(
            select(Event)
            .options(selectinload(Event.categories), selectinload(Event.tags))
            .where(*filters)
            .order_by(Event.created_at.desc(), Event.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.unique().all()), int(total or 0)

    async def get_tags_by_names(self, names: list[str]) -> list[Tag]:
        if not names:
            return []
        result = await self.session.scalars(
            select(Tag).where(func.lower(Tag.name).in_([name.lower() for name in names]))
        )
        return list(result.all())
