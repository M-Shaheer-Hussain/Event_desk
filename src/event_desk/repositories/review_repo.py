from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.review import Review
from src.event_desk.models.review_reply import ReviewReply


class ReviewRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def has_eligible_booking(self, user_id: UUID, event_id: UUID) -> bool:
        booking_id = await self.session.scalar(
            select(Booking.id)
            .join(Event, Event.id == Booking.event_id)
            .where(
                Booking.user_id == user_id,
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
                Event.status == EventStatus.COMPLETED,
                Event.deleted_at.is_(None),
            )
            .limit(1)
        )
        return booking_id is not None

    async def get_by_user_and_event(
        self, user_id: UUID, event_id: UUID
    ) -> Review | None:
        return await self.session.scalar(
            select(Review).where(
                Review.user_id == user_id,
                Review.event_id == event_id,
                Review.deleted_at.is_(None),
            )
        )

    async def get_by_id(self, review_id: UUID, for_update: bool = False) -> Review | None:
        query = (
            select(Review)
            .options(selectinload(Review.event), selectinload(Review.reply))
            .where(Review.id == review_id, Review.deleted_at.is_(None))
        )
        if for_update:
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def list_for_event(
        self, event_id: UUID, page: int, page_size: int
    ) -> tuple[list[Review], int]:
        filters = [
            Review.event_id == event_id,
            Review.deleted_at.is_(None),
        ]
        total = await self.session.scalar(
            select(func.count(Review.id)).where(*filters)
        )
        result = await self.session.scalars(
            select(Review)
            .options(selectinload(Review.reply))
            .where(*filters)
            .order_by(Review.created_at.desc(), Review.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.all()), int(total or 0)

    async def add_review(self, review: Review) -> None:
        self.session.add(review)
        await self.session.flush()

    async def add_reply(self, reply: ReviewReply) -> None:
        self.session.add(reply)
        await self.session.flush()
