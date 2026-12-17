from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from src.event_desk.models.notification import NotificationType


class NotificationStatusUpdateRequest(BaseModel):
    is_read: bool


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    notification_type: NotificationType
    message: str
    is_read: bool
    created_at: datetime


class NotificationPageResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
