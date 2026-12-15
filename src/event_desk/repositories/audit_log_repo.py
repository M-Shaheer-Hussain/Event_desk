from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.event_desk.models.audit_log import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, audit_log: AuditLog) -> None:
        self.session.add(audit_log)
        await self.session.flush()

    async def list_logs(
        self,
        page: int,
        page_size: int,
        action: str | None = None,
        entity_type: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> tuple[list[AuditLog], int]:
        filters = []
        if action is not None:
            filters.append(AuditLog.action == action)
        if entity_type is not None:
            filters.append(AuditLog.entity_type == entity_type)
        if actor_user_id is not None:
            filters.append(AuditLog.actor_user_id == actor_user_id)

        total = await self.session.scalar(
            select(func.count(AuditLog.id)).where(*filters)
        )
        result = await self.session.scalars(
            select(AuditLog)
            .options(selectinload(AuditLog.actor))
            .where(*filters)
            .order_by(AuditLog.created_at.desc(), AuditLog.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.all()), int(total or 0)
