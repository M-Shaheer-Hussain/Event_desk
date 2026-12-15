from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event, EventStatus


class EventMaintenanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_events_due_for_reminder(
        self, now: datetime, reminder_cutoff: datetime
    ) -> list[Event]:
        result = await self.session.scalars(
            select(Event)
            .where(
                Event.status == EventStatus.PUBLISHED,
                Event.deleted_at.is_(None),
                Event.reminder_sent_at.is_(None),
                Event.starts_at > now,
                Event.starts_at <= reminder_cutoff,
            )
            .order_by(Event.starts_at.asc(), Event.id.asc())
            .with_for_update(skip_locked=True)
        )
        return list(result.all())

    async def get_active_attendee_ids(self, event_id: UUID) -> list[UUID]:
        result = await self.session.scalars(
            select(Booking.user_id)
            .where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
            .distinct()
        )
        return list(result.all())

    async def get_events_due_for_completion(self, now: datetime) -> list[Event]:
        result = await self.session.scalars(
            select(Event)
            .where(
                Event.status == EventStatus.PUBLISHED,
                Event.deleted_at.is_(None),
                Event.starts_at <= now,
            )
            .order_by(Event.starts_at.asc(), Event.id.asc())
            .with_for_update(skip_locked=True)
        )
        return list(result.all())
