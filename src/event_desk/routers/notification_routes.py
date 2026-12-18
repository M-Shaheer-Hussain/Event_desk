from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
)
from src.event_desk.models.notification import NotificationType
from src.event_desk.schemas.notifications import (
    NotificationPageResponse,
    NotificationResponse,
    NotificationStatusUpdateRequest,
)
from src.event_desk.service.notification_service import NotificationService

notification_router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    dependencies=[Depends(get_current_user)],
)


def get_notification_service(
    session: AsyncSession = Depends(get_db_session),    #noqa
) -> NotificationService:
    return NotificationService(session)


@notification_router.get("", response_model=NotificationPageResponse)
async def list_my_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    notification_type: NotificationType | None = None,
    is_read: bool | None = None,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: NotificationService = Depends(get_notification_service),   #noqa
):
    return await service.list_my_notifications(
        current_user,
        page,
        page_size,
        notification_type,
        is_read,
    )


@notification_router.patch(
    "/{notification_id}", response_model=NotificationResponse
)
async def update_notification_read_status(
    notification_id: UUID,
    payload: NotificationStatusUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: NotificationService = Depends(get_notification_service),   #noqa
):
    return await service.set_read_status(
        current_user,
        notification_id,
        payload.is_read,
    )
