from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
    require_roles,
)
from src.event_desk.models.roles_enum import UserRole
from src.event_desk.schemas.events import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
)
from src.event_desk.service.category_service import CategoryService

require_events_view_published = require_permissions("events:view_published")
require_admin = require_roles(UserRole.ADMIN)

category_router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
    dependencies=[Depends(require_events_view_published)],
)
admin_category_router = APIRouter(
    prefix="/admin/categories",
    tags=["Admin categories"],
    dependencies=[Depends(require_admin)],
)


def get_category_service(
    session: AsyncSession = Depends(get_db_session),    #noqa
) -> CategoryService:
    return CategoryService(session)


@category_router.get("", response_model=list[CategoryResponse])
async def list_categories(
    service: CategoryService = Depends(get_category_service),   #noqa
):
    return await service.list_categories()


@admin_category_router.post(
    "", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED
)
async def create_category(
    payload: CategoryCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),   #noqa
    service: CategoryService = Depends(get_category_service),   #noqa
):
    return await service.create_category(current_user, payload)


@admin_category_router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: UUID,
    payload: CategoryUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),   #noqa
    service: CategoryService = Depends(get_category_service),   #noqa
):
    return await service.update_category(current_user, category_id, payload)


@admin_category_router.delete(
    "/{category_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_category(
    category_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),   #noqa
    service: CategoryService = Depends(get_category_service),   #noqa
):
    await service.delete_category(current_user, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
