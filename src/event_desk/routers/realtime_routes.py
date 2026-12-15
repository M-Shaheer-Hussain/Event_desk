from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.core.security import decode_access_token
from src.event_desk.database.database import get_db_session
from src.event_desk.models.booking import Booking
from src.event_desk.models.event import Event, EventStatus
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.user import User
from src.event_desk.service.realtime_manager import realtime_manager

realtime_router = APIRouter()


async def authenticate_websocket(
    websocket: WebSocket,
    session: AsyncSession,
    required_permission: str,
) -> UUID | None:
    access_token = websocket.query_params.get("access_token")
    if access_token is None:
        await websocket.close(code=1008, reason="Access token required")
        return None

    try:
        token_payload = decode_access_token(access_token)
        user_id = UUID(token_payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        await websocket.close(code=1008, reason="Invalid access token")
        return None

    user = await session.scalar(
        select(User)
        .options(
            selectinload(User.role)
            .selectinload(Role.role_permissions)
            .selectinload(RolePermission.permission)
        )
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if user is None or user.role is None:
        await websocket.close(code=1008, reason="User account is unavailable")
        return None

    permissions = {
        role_permission.permission.permission_key
        for role_permission in user.role.role_permissions
    }
    if required_permission not in permissions:
        await websocket.close(code=1008, reason="Permission denied")
        return None
    return user_id


@realtime_router.websocket("/ws/events/{event_id}")
async def event_ticket_updates(
    websocket: WebSocket,
    event_id: UUID,
    session: AsyncSession = Depends(get_db_session),    #noqa
):
    user_id = await authenticate_websocket(
        websocket, session, "events:view_published"
    )
    if user_id is None:
        return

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

    await realtime_manager.connect_to_event(event_id, websocket)
    try:
        booked_quantity = await session.scalar(
            select(func.coalesce(func.sum(Booking.quantity), 0)).where(
                Booking.event_id == event_id,
                Booking.deleted_at.is_(None),
            )
        )
        await websocket.send_json(
            {
                "type": "ticket_availability",
                "event_id": str(event_id),
                "remaining_tickets": event.total_tickets - int(booked_quantity or 0),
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
    session: AsyncSession = Depends(get_db_session),    #noqa
):
    user_id = await authenticate_websocket(
        websocket, session, "notifications:view_own"
    )
    if user_id is None:
        return

    await realtime_manager.connect_to_user(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_manager.disconnect_from_user(user_id, websocket)
