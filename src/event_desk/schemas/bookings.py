from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.event_desk.models.event import EventStatus


class BookingCreateRequest(BaseModel):
    quantity: int = Field(gt=0)


class BookingEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    venue: str
    starts_at: datetime
    status: EventStatus


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_id: UUID
    quantity: int
    created_at: datetime
    event: BookingEventResponse


class BookingCreateResponse(BaseModel):
    booking: BookingResponse
    remaining_tickets: int


class BookingPageResponse(BaseModel):
    items: list[BookingResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
