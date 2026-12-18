from __future__ import annotations

from math import ceil
from typing import TYPE_CHECKING, Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.models.audit_log import AuditLog
from src.event_desk.repositories.audit_log_repo import AuditLogRepository

if TYPE_CHECKING:
    from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser


def record_audit(
    session: AsyncSession,
    actor: AuthenticatedUser | None,
    action: str,
    entity_type: str,
    entity_id: UUID,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor.id if actor is not None else None,
        actor_email=actor.email if actor is not None else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
    )
    session.add(entry)
    return entry


class AuditLogService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = AuditLogRepository(session)

    async def list_logs(
        self,
        current_user: AuthenticatedUser,
        page: int,
        page_size: int,
        action: str | None = None,
        entity_type: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> dict:
        if "audit_logs:view" not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view audit logs",
            )

        logs, total = await self.repo.list_logs(
            page=page,
            page_size=page_size,
            action=action,
            entity_type=entity_type,
            actor_user_id=actor_user_id,
        )
        return {
            "items": logs,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }
