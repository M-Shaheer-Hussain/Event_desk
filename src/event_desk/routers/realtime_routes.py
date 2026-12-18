import asyncio
import json
from uuid import UUID

import jwt
from fastapi import (
    APIRouter,
    Depends,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
)
from sqlalchemy import func, select

from src.event_desk.core.config import settings
from src.event_desk.database.database import AsyncSessionLocal
from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.user import User
from src.event_desk.service.auth_service import AuthService
from src.event_desk.service.realtime_manager import realtime_manager


def _is_allowed_origin(websocket: WebSocket) -> bool:
    origin = websocket.headers.get("origin")
    if origin is None:
        return True
    normalized_origin = origin.strip().rstrip("/")
    return normalized_origin in settings.CORS_ORIGINS


def _extract_bearer_token(websocket: WebSocket) -> str | None:
    auth_header = websocket.headers.get("authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return None


async def _authenticate_user_token(access_token: str) -> tuple[UUID | None, str | None]:
    try:
        token_payload = AuthService.decode_access_token(access_token)
        user_id = UUID(token_payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None, "Invalid access token"

    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User).where(
                User.id == user_id,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )

    if user is None:
        return None, "User account is unavailable"
    return user_id, None


def require_allowed_origin(websocket: WebSocket) -> None:
    if not _is_allowed_origin(websocket):
        raise WebSocketException(code=1008, reason="Origin not allowed")


async def get_event_remaining_tickets(event_id: UUID) -> int:
    async with AsyncSessionLocal() as session:
        event = await session.scalar(
            select(Event).where(
                Event.id == event_id,
                Event.status == EventStatus.PUBLISHED,
                Event.deleted_at.is_(None),
            )
        )
        if event is None:
            raise WebSocketException(code=1008, reason="Published event not found")

        booked_quantity = await session.scalar(
            select(func.coalesce(func.sum(Booking.quantity), 0)).where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
        )
        return event.total_tickets - int(booked_quantity or 0)


async def get_ws_user_id_from_header(websocket: WebSocket) -> UUID | None:
    header_token = _extract_bearer_token(websocket)
    if header_token is None:
        return None
    user_id, error_reason = await _authenticate_user_token(header_token)
    if user_id is None:
        raise WebSocketException(
            code=1008, reason=error_reason or "Invalid access token"
        )
    return user_id


realtime_router = APIRouter(dependencies=[Depends(require_allowed_origin)])


@realtime_router.websocket("/ws/events/{event_id}")
async def event_ticket_updates(
    websocket: WebSocket,
    event_id: UUID,
    remaining_tickets: int = Depends(get_event_remaining_tickets), 
):
    # DB session is closed here before keeping the WebSocket open
    connected = await realtime_manager.connect_to_event(
        event_id,
        websocket,
        max_connections=settings.WS_MAX_CONNECTIONS_PER_EVENT,
    )
    if not connected:
        await websocket.close(code=1013, reason="Event connection limit reached")
        return
    try:
        await websocket.send_json(
            {
                "type": "ticket_availability",
                "event_id": str(event_id),
                "remaining_tickets": remaining_tickets,
            }
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_manager.disconnect_from_event(event_id, websocket)


@realtime_router.websocket("/ws/notifications")
async def user_notifications(
    websocket: WebSocket,
    header_user_id: UUID | None = Depends(get_ws_user_id_from_header),  #noqa
):
    if header_user_id is not None:
        user_id = header_user_id
        connected = await realtime_manager.connect_to_user(
            user_id,
            websocket,
            max_connections=settings.WS_MAX_CONNECTIONS_PER_USER,
        )
        if not connected:
            await websocket.close(code=1013, reason="User connection limit reached")
            return
    else:
        await websocket.accept()
        try:
            raw_message = await asyncio.wait_for(
                websocket.receive_text(),
                timeout=settings.WS_AUTH_TIMEOUT_SECONDS,
            )
        except TimeoutError:
            await websocket.close(code=1008, reason="Authentication timeout")
            return
        except WebSocketDisconnect:
            return

        try:
            auth_payload = json.loads(raw_message)
        except json.JSONDecodeError:
            await websocket.close(code=1008, reason="Access token required")
            return

        if (
            not isinstance(auth_payload, dict)
            or auth_payload.get("type") != "auth"
            or not isinstance(auth_payload.get("token"), str)
            or not auth_payload["token"].strip()
        ):
            await websocket.close(code=1008, reason="Access token required")
            return

        user_id, error_reason = await _authenticate_user_token(
            auth_payload["token"].strip()
        )
        if user_id is None:
            await websocket.close(code=1008, reason=error_reason or "Invalid access token")
            return

        connected = await realtime_manager.connect_to_user(
            user_id,
            websocket,
            accept=False,
            max_connections=settings.WS_MAX_CONNECTIONS_PER_USER,
        )
        if not connected:
            await websocket.close(code=1013, reason="User connection limit reached")
            return
        await websocket.send_json({"type": "auth_ok"})

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_manager.disconnect_from_user(user_id, websocket)
