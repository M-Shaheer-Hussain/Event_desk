import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from src.event_desk.database.database import AsyncSessionLocal
from src.event_desk.models.event import EventStatus
from src.event_desk.models.notification import NotificationType
from src.event_desk.repositories.event_maintenance_repo import (
    EventMaintenanceRepository,
)
from src.event_desk.service.audit_log_service import record_audit
from src.event_desk.service.notification_service import (
    deliver_live_notifications,
    stage_notifications,
)

logger = logging.getLogger(__name__)

REMINDER_LEAD_TIME = timedelta(hours=24)
JOB_INTERVAL_SECONDS = 60


class EventMaintenanceService:
    async def process_due_events(self) -> None:
        now = datetime.now(UTC)
        reminder_cutoff = now + REMINDER_LEAD_TIME
        reminders: list[tuple[UUID, str]] = []
        reminder_event_count = 0

        async with AsyncSessionLocal() as session:
            repo = EventMaintenanceRepository(session)
            try:
                reminder_events = await repo.get_events_due_for_reminder(
                    now, reminder_cutoff
                )
                for event in reminder_events:
                    attendee_ids = await repo.get_active_attendee_ids(event.id)
                    event.reminder_sent_at = now
                    message = (
                        f"Reminder: '{event.title}' starts at "
                        f"{event.starts_at.isoformat()}."
                    )
                    queued_user_ids = stage_notifications(
                        session,
                        attendee_ids,
                        message,
                        NotificationType.EVENT,
                    )
                    if queued_user_ids:
                        reminder_event_count += 1
                        reminders.extend(
                            (user_id, message) for user_id in queued_user_ids
                        )

                events_to_complete = await repo.get_events_due_for_completion(now)
                for event in events_to_complete:
                    event.status = EventStatus.COMPLETED
                    event.updated_at = now
                    record_audit(
                        session,
                        None,
                        "event.completed",
                        "event",
                        event.id,
                        {"title": event.title, "source": "event_maintenance"},
                    )

                await session.commit()
            except Exception:
                await session.rollback()
                raise

        if reminders:
            logger.info(
                "Created %d %s reminder notifications across %d event(s)",
                len(reminders),
                NotificationType.EVENT.value,
                reminder_event_count,
            )
            await deliver_live_notifications(reminders)

    async def run_periodically(self) -> None:
        while True:
            try:
                await self.process_due_events()
            except Exception:
                logger.exception("Scheduled event maintenance failed")
            await asyncio.sleep(JOB_INTERVAL_SECONDS)