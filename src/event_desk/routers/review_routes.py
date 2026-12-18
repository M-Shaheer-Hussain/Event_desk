from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
)
from src.event_desk.schemas.reviews import (
    ReviewCreateRequest,
    ReviewPageResponse,
    ReviewReplyCreateRequest,
    ReviewReplyResponse,
    ReviewResponse,
    ReviewUpdateRequest,
)
from src.event_desk.service.review_service import ReviewService

require_events_view_published = require_permissions("events:view_published")

review_router = APIRouter(
    tags=["Reviews"],
    dependencies=[Depends(get_current_user)],
)


def get_review_service(
    session: AsyncSession = Depends(get_db_session),    #noqa
) -> ReviewService:
    return ReviewService(session)


@review_router.get(
    "/events/{event_id}/reviews",
    response_model=ReviewPageResponse,
    dependencies=[Depends(require_events_view_published)],
)
async def list_event_reviews(
    event_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: ReviewService = Depends(get_review_service),   #noqa
):
    return await service.list_event_reviews(event_id, page, page_size)


@review_router.post(
    "/events/{event_id}/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    event_id: UUID,
    payload: ReviewCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: ReviewService = Depends(get_review_service),   #noqa
):
    return await service.create_review(
        current_user, event_id, payload, background_tasks
    )


@review_router.patch("/reviews/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: UUID,
    payload: ReviewUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: ReviewService = Depends(get_review_service),   #noqa
):
    return await service.update_review(current_user, review_id, payload)


@review_router.delete(
    "/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_review(
    review_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: ReviewService = Depends(get_review_service),   #noqa
):
    await service.delete_review(current_user, review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@review_router.post(
    "/reviews/{review_id}/reply",
    response_model=ReviewReplyResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_review_reply(
    review_id: UUID,
    payload: ReviewReplyCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),    #noqa
    service: ReviewService = Depends(get_review_service),   #noqa
):
    return await service.create_reply(
        current_user, review_id, payload, background_tasks
    )
