from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.models.notification import Notification, NotificationType


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, notification: Notification) -> None:
        self.session.add(notification)
        await self.session.flush()

    async def get_for_user(
        self, notification_id: UUID, user_id: UUID, for_update: bool = False
    ) -> Notification | None:
        query = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        if for_update:
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def list_for_user(
        self,
        user_id: UUID,
        page: int,
        page_size: int,
        notification_type: NotificationType | None,
        is_read: bool | None,
    ) -> tuple[list[Notification], int]:
        filters = [Notification.user_id == user_id]
        if notification_type is not None:
            filters.append(Notification.notification_type == notification_type)
        if is_read is not None:
            filters.append(Notification.is_read.is_(is_read))

        total = await self.session.scalar(
            select(func.count(Notification.id)).where(*filters)
        )
        result = await self.session.scalars(
            select(Notification)
            .where(*filters)
            .order_by(Notification.created_at.desc(), Notification.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.all()), int(total or 0)
