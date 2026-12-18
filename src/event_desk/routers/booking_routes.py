from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
)
from src.event_desk.schemas.bookings import (
    BookingCreateRequest,
    BookingCreateResponse,
    BookingPageResponse,
)
from src.event_desk.service.booking_service import BookingService

booking_router = APIRouter(
    tags=["Bookings"],
    dependencies=[Depends(get_current_user)],
)


def get_booking_service(
    session: AsyncSession = Depends(get_db_session),    #noqa
) -> BookingService:
    return BookingService(session)


@booking_router.post(
    "/events/{event_id}/bookings",
    response_model=BookingCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_booking(
    event_id: UUID,
    payload: BookingCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: BookingService = Depends(get_booking_service), #noqa
):
    return await service.create_booking(
        current_user, event_id, payload, background_tasks
    )


@booking_router.get("/bookings/me", response_model=BookingPageResponse)
async def list_my_bookings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: BookingService = Depends(get_booking_service), #noqa
):
    return await service.list_my_bookings(current_user, page, page_size)


@booking_router.delete(
    "/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def cancel_booking(
    booking_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: BookingService = Depends(get_booking_service), #noqa
):
    await service.cancel_booking(current_user, booking_id, background_tasks)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
