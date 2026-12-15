from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from src.event_desk.service.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service(session: AsyncSession = Depends(get_db_session)):  #noqa
    return AuthService(session)


@router.post("/register",response_model=UserResponse,status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest,service: AuthService = Depends(get_auth_service)):  # noqa
    user = await service.register_user(payload)
    return UserResponse.model_validate(user)


@router.post("/login",response_model=TokenResponse,status_code=status.HTTP_200_OK,)
async def login(payload: LoginRequest,service: AuthService = Depends(get_auth_service)):    #noqa
    return await service.login_user(payload)


@router.post("/refresh",response_model=TokenResponse,status_code=status.HTTP_200_OK,)
async def refresh_token(payload: RefreshRequest,service: AuthService = Depends(get_auth_service)):  #noqa
    return await service.refresh_session(payload.refresh_token)


@router.post("/logout",status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: LogoutRequest,service: AuthService = Depends(get_auth_service)):  # noqa
    await service.logout_user(payload.refresh_token)