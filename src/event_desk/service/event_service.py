from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.category import Category
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.notification import NotificationType
from src.event_desk.models.roles_enum import UserRole
from src.event_desk.models.tag import Tag
from src.event_desk.repositories.booking_repo import BookingRepository
from src.event_desk.repositories.category_repo import CategoryRepository
from src.event_desk.repositories.event_repo import EventRepository
from src.event_desk.schemas.events import EventCreateRequest, EventUpdateRequest
from src.event_desk.service.audit_log_service import record_audit
from src.event_desk.service.notification_service import send_notifications_bulk


class EventService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = EventRepository(session)
        self.booking_repo = BookingRepository(session)
        self.category_repo = CategoryRepository(session)

    async def list_public_events(
        self,
        page: int,
        page_size: int,
        category_id: UUID | None,
        starts_after: datetime | None,
        starts_before: datetime | None,
        tag: str | None,
        sort_by: str,
        sort_order: str,
    ) -> dict:
        if (
            starts_after is not None
            and starts_before is not None
            and starts_after > starts_before
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="starts_after must be earlier than or equal to starts_before",
            )

        events, total = await self.repo.get_public_events(
            page=page,
            page_size=page_size,
            category_id=category_id,
            starts_after=starts_after,
            starts_before=starts_before,
            tag=tag,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return {
            "items": events,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def get_public_event(self, event_id: UUID) -> Event:
        event = await self.repo.get_by_id(event_id)
        if event is None or event.status != EventStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )
        return event

    async def list_managed_events(
        self,
        current_user: AuthenticatedUser,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        if current_user.role == UserRole.ADMIN:
            self._require_permission(current_user, "events:edit_any")
            events, total = await self.repo.list_all_active(
                page=page, page_size=page_size
            )
        else:
            self._require_permission(current_user, "events:edit_own")
            events, total = await self.repo.list_for_organizer(
                current_user.id, page=page, page_size=page_size
            )
        return {
            "items": events,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def create_event(
        self, current_user: AuthenticatedUser, payload: EventCreateRequest
    ) -> Event:
        self._require_permission(current_user, "events:create")
        categories = await self._get_active_categories(payload.category_ids)
        tags = await self._resolve_tags(payload.tags)
        event = Event(
            organizer_id=current_user.id,
            categories=categories,
            title=payload.title,
            description=payload.description,
            venue=payload.venue,
            starts_at=payload.starts_at,
            ticket_price=payload.ticket_price,
            total_tickets=payload.total_tickets,
            status=EventStatus.DRAFT,
            tags=tags,
        )
        self.session.add(event)
        await self.session.flush()
        record_audit(
            self.session,
            current_user,
            "event.created",
            "event",
            event.id,
            {"title": event.title},
        )
        await self.session.commit()
        return event

    async def update_event(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        payload: EventUpdateRequest,
        background_tasks: BackgroundTasks,
    ) -> Event:
        event = await self._get_manageable_event(
            current_user, event_id, "events:edit_own", "events:edit_any"
        )
        if event.status in (EventStatus.CANCELLED, EventStatus.COMPLETED):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cancelled or completed events cannot be edited",
            )

        update_fields = payload.model_fields_set
        if (
            "starts_at" in update_fields
            and payload.starts_at is not None
            and payload.starts_at <= datetime.now(UTC)
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Event start time must be in the future",
            )

        if "total_tickets" in update_fields and payload.total_tickets is not None:
            booked_quantity = await self.booking_repo.get_active_ticket_count(event.id)
            if payload.total_tickets < booked_quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ticket capacity cannot be lower than the number of "
                        "tickets already booked"
                    ),
                )

        material_labels = {
            "title": "title",
            "venue": "venue",
            "starts_at": "start time",
            "ticket_price": "ticket price",
        }
        changed_fields: list[str] = []
        changed_material_fields: list[str] = []
        for field_name in (
            "title",
            "description",
            "venue",
            "starts_at",
            "ticket_price",
            "total_tickets",
        ):
            value = getattr(payload, field_name)
            if (
                field_name in update_fields
                and value is not None
                and getattr(event, field_name) != value
            ):
                setattr(event, field_name, value)
                changed_fields.append(field_name)
                if field_name == "starts_at":
                    event.reminder_sent_at = None
                if field_name in material_labels:
                    changed_material_fields.append(material_labels[field_name])

        if "category_ids" in update_fields and payload.category_ids is not None:
            event.categories = await self._get_active_categories(payload.category_ids)
            changed_fields.append("category_ids")
        if "tags" in update_fields and payload.tags is not None:
            event.tags = await self._resolve_tags(payload.tags)
            changed_fields.append("tags")

        booked_user_ids: list[UUID] = []
        if event.status == EventStatus.PUBLISHED and changed_material_fields:
            booked_user_ids = await self.booking_repo.list_active_user_ids_for_event(
                event.id
            )

        if changed_fields:
            record_audit(
                self.session,
                current_user,
                "event.updated",
                "event",
                event.id,
                {"title": event.title, "updated_fields": changed_fields},
            )
        await self.session.commit()
        await self.session.refresh(event, attribute_names=["updated_at"])

        if booked_user_ids:
            changes_summary = ", ".join(changed_material_fields)
            message = f"The event '{event.title}' has updated details ({changes_summary})."
            background_tasks.add_task(
                send_notifications_bulk,
                booked_user_ids,
                message,
                NotificationType.EVENT,
            )
        return event

    async def publish_event(
        self, current_user: AuthenticatedUser, event_id: UUID
    ) -> Event:
        event = await self._get_manageable_event(
            current_user, event_id, "events:edit_own", "events:edit_any"
        )
        if event.status != EventStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only draft events can be published",
            )
        if event.starts_at <= datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot publish an event whose start time has already passed",
            )
        event.status = EventStatus.PUBLISHED
        record_audit(
            self.session,
            current_user,
            "event.published",
            "event",
            event.id,
            {"title": event.title},
        )
        await self.session.commit()
        await self.session.refresh(event, attribute_names=["updated_at"])
        return event

    async def cancel_event(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        background_tasks: BackgroundTasks,
    ) -> Event:
        event = await self._get_manageable_event(
            current_user, event_id, "events:cancel_own", "events:cancel_any"
        )
        if event.status == EventStatus.CANCELLED:
            return event
        if event.status == EventStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A completed event cannot be cancelled",
            )
        booked_user_ids = await self.booking_repo.list_active_user_ids_for_event(
            event.id
        )
        event.status = EventStatus.CANCELLED
        record_audit(
            self.session,
            current_user,
            "event.cancelled",
            "event",
            event.id,
            {"title": event.title},
        )
        await self.session.commit()
        await self.session.refresh(event, attribute_names=["updated_at"])
        if booked_user_ids:
            message = f"The event '{event.title}' has been cancelled."
            background_tasks.add_task(
                send_notifications_bulk,
                booked_user_ids,
                message,
                NotificationType.EVENT,
            )
        return event

    async def complete_event(
        self, current_user: AuthenticatedUser, event_id: UUID
    ) -> Event:
        event = await self._get_manageable_event(
            current_user, event_id, "events:edit_own", "events:edit_any"
        )
        if event.status != EventStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only published events can be completed",
            )
        if event.starts_at > datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An event cannot be completed before its start time",
            )
        event.status = EventStatus.COMPLETED
        record_audit(
            self.session,
            current_user,
            "event.completed",
            "event",
            event.id,
            {"title": event.title},
        )
        await self.session.commit()
        await self.session.refresh(event, attribute_names=["updated_at"])
        return event

    async def soft_delete_event(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        background_tasks: BackgroundTasks,
    ) -> None:
        event = await self._get_manageable_event(
            current_user, event_id, "events:edit_own", "events:edit_any"
        )
        now = datetime.now(UTC)
        booked_user_ids: list[UUID] = []
        cancelled_bookings: list[tuple[UUID, UUID, int]] = []
        if event.status != EventStatus.COMPLETED:
            cancelled_bookings = await self.booking_repo.cancel_active_bookings_for_event(
                event.id, now
            )
            if event.status != EventStatus.CANCELLED:
                booked_user_ids = list(
                    dict.fromkeys(user_id for _, user_id, _ in cancelled_bookings)
                )
            for booking_id, booking_user_id, quantity in cancelled_bookings:
                record_audit(
                    self.session,
                    current_user,
                    "booking.cancelled",
                    "booking",
                    booking_id,
                    {
                        "event_id": str(event.id),
                        "user_id": str(booking_user_id),
                        "quantity": quantity,
                        "reason": "event_deleted",
                    },
                )
        event.deleted_at = now
        record_audit(
            self.session,
            current_user,
            "event.deleted",
            "event",
            event.id,
            {
                "title": event.title,
                "cancelled_bookings": len(cancelled_bookings),
            },
        )
        await self.session.commit()
        if booked_user_ids:
            message = f"The event '{event.title}' has been cancelled."
            background_tasks.add_task(
                send_notifications_bulk,
                booked_user_ids,
                message,
                NotificationType.EVENT,
            )

    async def _get_manageable_event(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        own_permission: str,
        any_permission: str,
    ) -> Event:
        event = await self.repo.get_by_id(event_id, for_update=True)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )
        is_owner = event.organizer_id == current_user.id
        if current_user.role == UserRole.ADMIN:
            self._require_permission(current_user, any_permission)
        elif is_owner:
            self._require_permission(current_user, own_permission)
        else:
            self._require_permission(current_user, any_permission)
        return event

    async def _get_active_categories(self, category_ids: list[UUID]) -> list[Category]:
        categories = []
        for category_id in category_ids:
            category = await self.category_repo.get_active_by_id(category_id)
            if category is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="One or more selected categories do not exist or are inactive",
                )
            categories.append(category)
        return categories

    async def _resolve_tags(self, names: list[str]) -> list[Tag]:
        if not names:
            return []

        existing_tags = await self.repo.get_tags_by_names(names)
        tags_by_name = {tag.name.casefold(): tag for tag in existing_tags}

        missing_names: list[str] = []
        seen_missing: set[str] = set()
        for name in names:
            normalized_name = name.casefold()
            if normalized_name not in tags_by_name and normalized_name not in seen_missing:
                seen_missing.add(normalized_name)
                missing_names.append(name)

        for name in missing_names:
            try:
                async with self.session.begin_nested():
                    tag = Tag(name=name)
                    self.session.add(tag)
                    await self.session.flush()
                tags_by_name[name.casefold()] = tag
            except IntegrityError:
                refetched = await self.repo.get_tags_by_names([name])
                if not refetched:
                    raise
                tags_by_name[name.casefold()] = refetched[0]

        return [tags_by_name[name.casefold()] for name in names]

    @staticmethod
    def _require_permission(
        current_user: AuthenticatedUser, permission: str
    ) -> None:
        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )