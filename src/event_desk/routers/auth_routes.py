from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.core.rate_limit import (
    check_login_email_limit,
    check_refresh_token_limit,
    check_register_email_limit,
    limit_auth_ip,
)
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


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(
            limit_auth_ip(
                "register",
                "AUTH_REGISTER_IP_LIMIT",
                "Too many registration attempts from this IP. Please try again later.",
            )
        )
    ],
)
async def register(payload: RegisterRequest,service: AuthService = Depends(get_auth_service)):  # noqa
    await check_register_email_limit(payload.email)
    user = await service.register_user(payload)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(
            limit_auth_ip(
                "login",
                "AUTH_LOGIN_IP_LIMIT",
                "Too many login attempts from this IP. Please try again later.",
            )
        )
    ],
)
async def login(payload: LoginRequest,service: AuthService = Depends(get_auth_service)):    #noqa
    await check_login_email_limit(payload.email)
    return await service.login_user(payload)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(
            limit_auth_ip(
                "refresh",
                "AUTH_REFRESH_IP_LIMIT",
                "Too many token refresh attempts from this IP. Please try again later.",
            )
        )
    ],
)
async def refresh_token(payload: RefreshRequest,service: AuthService = Depends(get_auth_service)):  #noqa
    await check_refresh_token_limit(payload.refresh_token)
    return await service.refresh_session(payload.refresh_token)


@router.post("/logout",status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: LogoutRequest,service: AuthService = Depends(get_auth_service)):  # noqa
    await service.logout_user(payload.refresh_token)