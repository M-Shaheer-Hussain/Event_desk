from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
)
from src.event_desk.schemas.auth import UserPageResponse, UserResponse
from src.event_desk.schemas.users import (
    PasswordChangeRequest,
    ProfileUpdateRequest,
    UserRoleUpdateRequest,
    UserStatusUpdateRequest,
)
from src.event_desk.service.user_service import UserService

require_profile_read_own = require_permissions("profile:read_own")
require_profile_update_own = require_permissions("profile:update_own")
require_password_update_own = require_permissions("password:update_own")
require_users_read = require_permissions("users:read")
require_users_role_update = require_permissions("users:role:update")
require_users_status_update = require_permissions("users:status:update")

user_router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(get_current_user)],
)
admin_user_router = APIRouter(
    prefix="/admin/users",
    tags=["Admin users"],
    dependencies=[Depends(get_current_user)],
)


def get_user_service(session: AsyncSession = Depends(get_db_session)):   # noqa
    return UserService(session)


@user_router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: AuthenticatedUser = Depends(require_profile_read_own),service: UserService = Depends(get_user_service)):   # noqa
    return await service.get_profile(current_user)


@user_router.patch("/me", response_model=UserResponse)
async def update_my_profile(payload: ProfileUpdateRequest,current_user: AuthenticatedUser = Depends(require_profile_update_own), #noqa
    service: UserService = Depends(get_user_service)):  #noqa

    return await service.update_profile(current_user, payload)


@user_router.patch("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_my_password(payload: PasswordChangeRequest,
    current_user: AuthenticatedUser = Depends(require_password_update_own),service: UserService = Depends(get_user_service)):    #noqa

    await service.change_password(current_user, payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_user_router.get(
    "",
    response_model=UserPageResponse,
    dependencies=[Depends(require_users_read)],
)
async def list_users(
    include_deleted: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: UserService = Depends(get_user_service),  # noqa
):
    return await service.list_users(
        include_deleted=include_deleted,
        page=page,
        page_size=page_size,
    )


@admin_user_router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(user_id: UUID,payload: UserRoleUpdateRequest,
    current_user: AuthenticatedUser = Depends(require_users_role_update),service: UserService = Depends(get_user_service)):  #noqa
    
    return await service.update_role(current_user, user_id, payload)


@admin_user_router.patch("/{user_id}/status", response_model=UserResponse)
async def update_user_status(user_id: UUID,payload: UserStatusUpdateRequest,
    current_user: AuthenticatedUser = Depends(require_users_status_update),service: UserService = Depends(get_user_service)):    #noqa
    return await service.update_status(current_user, user_id, payload)


@admin_user_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_user(user_id: UUID,
    current_user: AuthenticatedUser = Depends(require_users_status_update),service: UserService = Depends(get_user_service)):    #noqa
    
    await service.soft_delete_user(current_user, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_user_router.post("/{user_id}/restore",response_model=UserResponse,status_code=status.HTTP_200_OK)
async def restore_user(user_id: UUID,current_user: AuthenticatedUser = Depends(require_users_status_update),  # noqa: B008
    service: UserService = Depends(get_user_service)):  #noqa

    return await service.restore_user(current_user, user_id)
