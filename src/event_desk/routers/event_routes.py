from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
)
from src.event_desk.schemas.events import (
    EventCreateRequest,
    EventPageResponse,
    EventResponse,
    EventUpdateRequest,
)
from src.event_desk.service.event_service import EventService

require_events_view_published = require_permissions("events:view_published")

event_router = APIRouter(
    prefix="/events",
    tags=["Events"],
    dependencies=[Depends(get_current_user)],
)


def get_event_service(
    session: AsyncSession = Depends(get_db_session)):   #noqa
    return EventService(session)


def normalize_query_datetime(value: datetime | None):
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Filter datetimes must include a timezone",
        )
    return value.astimezone(UTC)


def get_starts_after(starts_after: datetime | None = None) -> datetime | None:
    return normalize_query_datetime(starts_after)


def get_starts_before(starts_before: datetime | None = None) -> datetime | None:
    return normalize_query_datetime(starts_before)


@event_router.get(
    "",
    response_model=EventPageResponse,
    dependencies=[Depends(require_events_view_published)],
)
async def list_published_events(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    category_id: UUID | None = None,
    starts_after: datetime | None = Depends(get_starts_after),    #noqa
    starts_before: datetime | None = Depends(get_starts_before),    #noqa
    tag: str | None = Query(default=None, min_length=1, max_length=50),
    sort_by: Literal["date", "price"] = "date",
    sort_order: Literal["asc", "desc"] = "asc",
    service: EventService = Depends(get_event_service)):    #noqa

    return await service.list_public_events(
        page=page,
        page_size=page_size,
        category_id=category_id,
        starts_after=starts_after,
        starts_before=starts_before,
        tag=tag,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@event_router.get("/managed", response_model=EventPageResponse)
async def list_managed_events(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service)):    #noqa

    return await service.list_managed_events(
        current_user, page=page, page_size=page_size
    )


@event_router.post(
    "", response_model=EventResponse, status_code=status.HTTP_201_CREATED
)
async def create_event(
    payload: EventCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service)    #noqa
):
    return await service.create_event(current_user, payload)


@event_router.get(
    "/{event_id}",
    response_model=EventResponse,
    dependencies=[Depends(require_events_view_published)],
)
async def get_published_event(
    event_id: UUID,
    service: EventService = Depends(get_event_service)  #noqa
):
    return await service.get_public_event(event_id)


@event_router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: UUID,
    payload: EventUpdateRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service)  #noqa
):
    return await service.update_event(current_user, event_id, payload, background_tasks)


@event_router.post("/{event_id}/publish", response_model=EventResponse)
async def publish_event(
    event_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service),     #noqa
):
    return await service.publish_event(current_user, event_id)


@event_router.post("/{event_id}/cancel", response_model=EventResponse)
async def cancel_event(
    event_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service), #noqa
):
    return await service.cancel_event(current_user, event_id, background_tasks)


@event_router.post("/{event_id}/complete", response_model=EventResponse)
async def complete_event(
    event_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service)  #noqa
):
    return await service.complete_event(current_user, event_id)


@event_router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_event(
    event_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: EventService = Depends(get_event_service)  #noqa
):
    await service.soft_delete_event(current_user, event_id, background_tasks)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
