import logging
from math import ceil
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import AsyncSessionLocal
from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.notification import Notification, NotificationType
from src.event_desk.repositories.notification_repo import NotificationRepository
from src.event_desk.service.realtime_manager import realtime_manager

logger = logging.getLogger(__name__)


async def send_notification(
    user_id: UUID,
    message: str,
    notification_type: NotificationType = NotificationType.EVENT,
) -> None:
    notification_id = None
    created_at = None
    try:
        async with AsyncSessionLocal() as session:
            notification = Notification(
                user_id=user_id,
                notification_type=notification_type,
                message=message,
            )
            session.add(notification)
            await session.commit()
            notification_id = notification.id
            created_at = notification.created_at
    except Exception:
        logger.exception("Could not persist notification for user %s", user_id)
        return

    try:
        await realtime_manager.send_user_notification(user_id, message)
    except Exception:
        logger.exception("Could not deliver live notification to user %s", user_id)

    logger.info(
        "Created %s notification %s for user %s at %s",
        notification_type.value,
        notification_id,
        user_id,
        created_at,
    )


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = NotificationRepository(session)
        self.session = session

    async def list_my_notifications(
        self,
        current_user: AuthenticatedUser,
        page: int,
        page_size: int,
        notification_type: NotificationType | None,
        is_read: bool | None,
    ) -> dict:
        self._require_permission(current_user, "notifications:view_own")
        notifications, total = await self.repo.list_for_user(
            user_id=current_user.id,
            page=page,
            page_size=page_size,
            notification_type=notification_type,
            is_read=is_read,
        )
        return {
            "items": notifications,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def set_read_status(
        self,
        current_user: AuthenticatedUser,
        notification_id: UUID,
        is_read: bool,
    ) -> Notification:
        self._require_permission(current_user, "notifications:view_own")
        notification = await self.repo.get_for_user(
            notification_id=notification_id,
            user_id=current_user.id,
        )
        if notification is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found",
            )
        notification.is_read = is_read
        await self.session.commit()
        return notification

    @staticmethod
    def _require_permission(
        current_user: AuthenticatedUser, permission: str
    ) -> None:
        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
