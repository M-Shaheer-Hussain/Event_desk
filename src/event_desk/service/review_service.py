from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.notification import NotificationType
from src.event_desk.models.review import Review
from src.event_desk.models.review_reply import ReviewReply
from src.event_desk.repositories.review_repo import ReviewRepository
from src.event_desk.schemas.reviews import (
    ReviewCreateRequest,
    ReviewReplyCreateRequest,
    ReviewUpdateRequest,
)
from src.event_desk.service.audit_log_service import record_audit
from src.event_desk.service.notification_service import send_notification


class ReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = ReviewRepository(session)

    async def create_review(
        self,
        current_user: AuthenticatedUser,
        event_id: UUID,
        payload: ReviewCreateRequest,
        background_tasks: BackgroundTasks,
    ) -> Review:
        self._require_permission(current_user, "reviews:create_if_booked")
        if not await self.repo.has_eligible_booking(current_user.id, event_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="A completed event booking is required to leave a review",
            )

        existing_review = await self.repo.get_by_user_and_event(
            current_user.id, event_id
        )
        if existing_review is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already reviewed this event",
            )

        review = Review(
            user_id=current_user.id,
            event_id=event_id,
            rating=payload.rating,
            comment=payload.comment,
        )
        self.repo.session.add(review)
        try:
            await self.session.flush()
            record_audit(
                self.session,
                current_user,
                "review.created",
                "review",
                review.id,
                {"event_id": str(event_id), "rating": payload.rating},
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already reviewed this event",
            ) from exc
        saved_review = await self.repo.get_by_id(review.id)
        if saved_review is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="The review was created but could not be loaded",
            )
        background_tasks.add_task(
            send_notification,
            saved_review.event.organizer_id,
            f"Your event '{saved_review.event.title}' received a new review.",
            NotificationType.REVIEW,
        )
        return saved_review

    async def list_event_reviews(
        self, event_id: UUID, page: int, page_size: int
    ) -> dict:
        reviews, total = await self.repo.list_for_event(event_id, page, page_size)
        return {
            "items": reviews,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def update_review(
        self,
        current_user: AuthenticatedUser,
        review_id: UUID,
        payload: ReviewUpdateRequest,
    ) -> Review:
        review = await self._get_review(review_id)
        self._authorize_review_management(current_user, review)

        changed_fields: list[str] = []
        if "rating" in payload.model_fields_set and payload.rating is not None:
            review.rating = payload.rating
            changed_fields.append("rating")
        if "comment" in payload.model_fields_set and payload.comment is not None:
            review.comment = payload.comment
            changed_fields.append("comment")
        if changed_fields:
            record_audit(
                self.session,
                current_user,
                "review.updated",
                "review",
                review.id,
                {
                    "event_id": str(review.event_id),
                    "review_owner_id": str(review.user_id),
                    "moderated": review.user_id != current_user.id,
                    "updated_fields": changed_fields,
                },
            )
        await self.session.commit()
        await self.session.refresh(review, attribute_names=["updated_at"])
        return review

    async def delete_review(
        self, current_user: AuthenticatedUser, review_id: UUID
    ) -> None:
        review = await self._get_review(review_id)
        self._authorize_review_management(current_user, review)
        review.deleted_at = datetime.now(UTC)
        record_audit(
            self.session,
            current_user,
            "review.deleted",
            "review",
            review.id,
            {
                "event_id": str(review.event_id),
                "review_owner_id": str(review.user_id),
                "moderated": review.user_id != current_user.id,
            },
        )
        await self.session.commit()

    async def create_reply(
        self,
        current_user: AuthenticatedUser,
        review_id: UUID,
        payload: ReviewReplyCreateRequest,
        background_tasks: BackgroundTasks,
    ) -> ReviewReply:
        review = await self._get_review(review_id)
        self._authorize_reply(current_user, review)
        if current_user.id == review.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot reply to your own review",
            )

        reply = ReviewReply(
            review_id=review.id,
            user_id=current_user.id,
            comment=payload.comment,
        )
        self.session.add(reply)
        try:
            await self.session.flush()
            record_audit(
                self.session,
                current_user,
                "review_reply.created",
                "review_reply",
                reply.id,
                {
                    "review_id": str(review.id),
                    "event_id": str(review.event_id),
                    "review_owner_id": str(review.user_id),
                },
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This review already has a reply",
            ) from exc
        background_tasks.add_task(
            send_notification,
            review.user_id,
            f"Your review for '{review.event.title}' received a reply.",
            NotificationType.REVIEW,
        )
        return reply

    async def _get_review(self, review_id: UUID) -> Review:
        review = await self.repo.get_by_id(review_id)
        if review is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Review not found",
            )
        return review

    @staticmethod
    def _authorize_review_management(
        current_user: AuthenticatedUser, review: Review
    ) -> None:
        if (
            review.user_id == current_user.id
            and "reviews:manage_own" in current_user.permissions
        ):
            return
        if "reviews:manage_any" in current_user.permissions:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage this review",
        )

    @staticmethod
    def _authorize_reply(
        current_user: AuthenticatedUser, review: Review
    ) -> None:
        if "reviews:reply_any" in current_user.permissions:
            return
        if (
            "reviews:reply_on_own_event" in current_user.permissions
            and review.event.organizer_id == current_user.id
        ):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to reply to this review",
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
