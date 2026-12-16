from uuid import UUID

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select

from src.event_desk.core.security import decode_access_token
from src.event_desk.database.database import AsyncSessionLocal
from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.user import User
from src.event_desk.service.realtime_manager import realtime_manager

realtime_router = APIRouter()


def _extract_bearer_token(websocket: WebSocket) -> str | None:
    auth_header = websocket.headers.get("authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return None


@realtime_router.websocket("/ws/events/{event_id}")
async def event_ticket_updates(
    websocket: WebSocket,
    event_id: UUID,
):
    async with AsyncSessionLocal() as session:
        event = await session.scalar(
            select(Event).where(
                Event.id == event_id,
                Event.status == EventStatus.PUBLISHED,
                Event.deleted_at.is_(None),
            )
        )
        if event is None:
            await websocket.close(code=1008, reason="Published event not found")
            return

        booked_quantity = await session.scalar(
            select(func.coalesce(func.sum(Booking.quantity), 0)).where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
        )
        remaining_tickets = event.total_tickets - int(booked_quantity or 0)

    # DB session is closed here before keeping the WebSocket open
    await realtime_manager.connect_to_event(event_id, websocket)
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
):
    access_token = _extract_bearer_token(websocket)
    if access_token is None:
        await websocket.close(code=1008, reason="Access token required")
        return

    try:
        token_payload = decode_access_token(access_token)
        user_id = UUID(token_payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        await websocket.close(code=1008, reason="Invalid access token")
        return

    async with AsyncSessionLocal() as session:
        user = await session.scalar(
            select(User).where(
                User.id == user_id,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )

    # DB session is closed here before keeping the WebSocket open
    if user is None:
        await websocket.close(code=1008, reason="User account is unavailable")
        return

    await realtime_manager.connect_to_user(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_manager.disconnect_from_user(user_id, websocket)