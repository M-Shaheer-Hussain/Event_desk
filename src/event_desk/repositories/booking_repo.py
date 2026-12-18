from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event


class BookingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_event_for_update(self, event_id: UUID) -> Event | None:
        return await self.session.scalar(
            select(Event).where(Event.id == event_id).with_for_update()
        )

    async def get_active_ticket_count(self, event_id: UUID) -> int:
        quantity = await self.session.scalar(
            select(func.coalesce(func.sum(Booking.quantity), 0)).where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
        )
        return int(quantity or 0)

    async def list_active_user_ids_for_event(self, event_id: UUID) -> list[UUID]:
        result = await self.session.scalars(
            select(Booking.user_id)
            .where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
            .distinct()
        )
        return list(result.all())

    async def cancel_active_bookings_for_event(
        self, event_id: UUID, deleted_at: datetime
    ) -> list[tuple[UUID, UUID, int]]:
        result = await self.session.execute(
            update(Booking)
            .where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
            .values(deleted_at=deleted_at)
            .returning(Booking.id, Booking.user_id, Booking.quantity)
        )
        return [(row.id, row.user_id, row.quantity) for row in result.all()]

    async def add_booking(self, booking: Booking) -> None:
        self.session.add(booking)
        await self.session.flush()

    async def get_user_booking(
        self, booking_id: UUID, user_id: UUID, for_update: bool = False
    ) -> Booking | None:
        query = (
            select(Booking)
            .where(
                Booking.id == booking_id,
                Booking.user_id == user_id,
                Booking.deleted_at.is_(None),
            )
            .options(selectinload(Booking.event))
        )
        if for_update:
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def get_booking_by_id(
        self, booking_id: UUID, for_update: bool = False
    ) -> Booking | None:
        query = (
            select(Booking)
            .where(
                Booking.id == booking_id,
                Booking.deleted_at.is_(None),
            )
            .options(selectinload(Booking.event))
        )
        if for_update:
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def list_for_user(
        self, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[Booking], int]:
        filters = [
            Booking.user_id == user_id,
            Booking.deleted_at.is_(None),
        ]
        total = await self.session.scalar(
            select(func.count(Booking.id)).where(*filters)
        )
        result = await self.session.scalars(
            select(Booking)
            .where(*filters)
            .options(selectinload(Booking.event))
            .order_by(Booking.created_at.desc(), Booking.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.all()), int(total or 0)

    async def get_event_for_booking_update(self, booking_id: UUID) -> Event | None:
        return await self.session.scalar(
            select(Event)
            .join(Booking, Booking.event_id == Event.id)
            .where(
                Booking.id == booking_id,
                Booking.deleted_at.is_(None),
            )
            .with_for_update(of=Event)
        )
