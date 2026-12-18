import asyncio
from uuid import UUID

from fastapi import WebSocket, WebSocketDisconnect


class RealtimeManager:
    """In-memory WebSocket connection registry and broadcaster.

    NOTE: Connection groups are stored per-process. Run Uvicorn with a single
    worker (--workers 1) unless replaced with a shared pub/sub backend (e.g. Redis).
    """

    def __init__(self) -> None:
        self._event_connections: dict[UUID, set[WebSocket]] = {}
        self._user_connections: dict[UUID, set[WebSocket]] = {}
        self._connections_lock = asyncio.Lock()

    async def connect_to_event(
        self,
        event_id: UUID,
        websocket: WebSocket,
        *,
        max_connections: int | None = None,
    ) -> bool:
        async with self._connections_lock:
            connections = self._event_connections.setdefault(event_id, set())
            if max_connections is not None and len(connections) >= max_connections:
                return False
            await websocket.accept()
            connections.add(websocket)
            return True

    async def connect_to_user(
        self,
        user_id: UUID,
        websocket: WebSocket,
        *,
        accept: bool = True,
        max_connections: int | None = None,
    ) -> bool:
        async with self._connections_lock:
            connections = self._user_connections.setdefault(user_id, set())
            if max_connections is not None and len(connections) >= max_connections:
                return False
            if accept:
                await websocket.accept()
            connections.add(websocket)
            return True

    async def disconnect_from_event(
        self, event_id: UUID, websocket: WebSocket
    ) -> None:
        async with self._connections_lock:
            connections = self._event_connections.get(event_id)
            if connections is not None:
                connections.discard(websocket)
                if not connections:
                    self._event_connections.pop(event_id, None)

    async def disconnect_from_user(
        self, user_id: UUID, websocket: WebSocket
    ) -> None:
        async with self._connections_lock:
            connections = self._user_connections.get(user_id)
            if connections is not None:
                connections.discard(websocket)
                if not connections:
                    self._user_connections.pop(user_id, None)

    async def publish_ticket_availability(
        self, event_id: UUID, remaining_tickets: int
    ) -> None:
        await self._broadcast(
            self._event_connections,
            event_id,
            {
                "type": "ticket_availability",
                "event_id": str(event_id),
                "remaining_tickets": remaining_tickets,
            },
        )

    async def send_user_notification(self, user_id: UUID, message: str) -> None:
        await self._broadcast(
            self._user_connections,
            user_id,
            {"type": "notification", "message": message},
        )

    async def _broadcast(
        self,
        connection_groups: dict[UUID, set[WebSocket]],
        group_id: UUID,
        message: dict[str, str | int],
    ) -> None:
        async with self._connections_lock:
            connections = list(connection_groups.get(group_id, set()))

        for websocket in connections:
            try:
                await websocket.send_json(message)
            except (RuntimeError, WebSocketDisconnect):
                if connection_groups is self._event_connections:
                    await self.disconnect_from_event(group_id, websocket)
                else:
                    await self.disconnect_from_user(group_id, websocket)


realtime_manager = RealtimeManager()
