import logging
from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.audit_log import AuditLog
from src.event_desk.models.booking import Booking
from src.event_desk.models.event import EventStatus
from src.event_desk.models.notification import NotificationType
from src.event_desk.repositories.booking_repo import BookingRepository
from src.event_desk.schemas.bookings import BookingCreateRequest
from src.event_desk.service.notification_service import send_notification
from src.event_desk.service.realtime_manager import realtime_manager

logger = logging.getLogger(__name__)


class BookingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = BookingRepository(session)

    async def create_booking(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        payload: BookingCreateRequest,
        background_tasks: BackgroundTasks,
    ) -> dict:
        self._require_permission(current_user, "bookings:create")
        try:
            event = await self.repo.get_event_for_update(event_id)
            if event is None or event.deleted_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Event not found",
                )
            if event.status != EventStatus.PUBLISHED:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Tickets can only be booked for published events",
                )
            if event.starts_at <= datetime.now(UTC):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Tickets cannot be booked after the event has started",
                )

            booked_quantity = await self.repo.get_active_ticket_count(event_id)
            remaining_tickets = event.total_tickets - booked_quantity
            if payload.quantity > remaining_tickets:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Only {remaining_tickets} tickets remain",
                )

            booking = Booking(
                user_id=current_user.id,
                event_id=event.id,
                quantity=payload.quantity,
                event=event,
            )
            await self.repo.add_booking(booking)
            self.session.add(
                AuditLog(
                    actor_user_id=current_user.id,
                    actor_email=current_user.email,
                    action="booking.created",
                    entity_type="booking",
                    entity_id=booking.id,
                    details={
                        "event_id": str(event.id),
                        "quantity": payload.quantity,
                    },
                )
            )
            remaining_tickets -= payload.quantity
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        await self._publish_ticket_availability(event_id, remaining_tickets)
        background_tasks.add_task(
            send_notification,
            current_user.id,
            f"Your booking for {event.title} is confirmed ({payload.quantity} tickets).",
            NotificationType.BOOKING,
        )
        booking = await self.repo.get_booking_by_id(booking.id)
        return {"booking": booking, "remaining_tickets": remaining_tickets}


    async def cancel_booking(
        self,
        current_user: AuthenticatedUser,
        booking_id: UUID,
        background_tasks: BackgroundTasks,
    ) -> int:
        try:
            event = await self.repo.get_event_for_booking_update(booking_id)
            if event is None or event.deleted_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Booking not found",
                )
            if event.status == EventStatus.CANCELLED:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Bookings cannot be cancelled for a cancelled event",
                )
            if event.status == EventStatus.COMPLETED:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Bookings cannot be cancelled for a completed event",
                )

            booking = await self.repo.get_booking_by_id(booking_id, for_update=True)
            if booking is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Booking not found",
                )
            self._authorize_cancellation(current_user, booking.user_id)

            booking.deleted_at = datetime.now(UTC)
            await self.session.flush()
            self.session.add(
                AuditLog(
                    actor_user_id=current_user.id,
                    actor_email=current_user.email,
                    action="booking.cancelled",
                    entity_type="booking",
                    entity_id=booking.id,
                    details={
                        "event_id": str(event.id),
                        "quantity": booking.quantity,
                    },
                )
            )
            booked_quantity = await self.repo.get_active_ticket_count(event.id)
            remaining_tickets = event.total_tickets - booked_quantity
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        await self._publish_ticket_availability(event.id, remaining_tickets)
        background_tasks.add_task(
            send_notification,
            booking.user_id,
            f"Your booking for {event.title} has been cancelled.",
            NotificationType.BOOKING,
        )
        return remaining_tickets

    async def list_my_bookings(
        self, current_user: AuthenticatedUser, page: int, page_size: int
    ) -> dict:
        self._require_permission(current_user, "bookings:create")
        bookings, total = await self.repo.list_for_user(
            current_user.id, page, page_size
        )
        return {
            "items": bookings,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def _publish_ticket_availability(
        self, event_id: UUID, remaining_tickets: int
    ) -> None:
        try:
            await realtime_manager.publish_ticket_availability(
                event_id, remaining_tickets
            )
        except Exception:
            logger.exception("Could not broadcast ticket availability for %s", event_id)

    @staticmethod
    def _authorize_cancellation(
        current_user: AuthenticatedUser, booking_owner_id: UUID
    ) -> None:
        if "bookings:cancel_any" in current_user.permissions:
            return
        if (
            booking_owner_id == current_user.id
            and "bookings:cancel_own" in current_user.permissions
        ):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to cancel this booking",
        )

    @staticmethod
    def _require_permission(
        current_user: AuthenticatedUser, permission: str
    ) -> None:
        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
