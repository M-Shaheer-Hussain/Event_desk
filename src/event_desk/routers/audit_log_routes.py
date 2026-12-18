from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session
from src.event_desk.dependencies.auth_dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
)
from src.event_desk.schemas.audit_logs import AuditLogPageResponse
from src.event_desk.service.audit_log_service import AuditLogService

require_audit_logs_view = require_permissions("audit_logs:view")

audit_log_router = APIRouter(
    prefix="/admin/audit-logs",
    tags=["Audit logs"],
    dependencies=[Depends(require_audit_logs_view)],
)


def get_audit_log_service(
    session: AsyncSession = Depends(get_db_session),    #noqa
) -> AuditLogService:
    return AuditLogService(session)


@audit_log_router.get("", response_model=AuditLogPageResponse)
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    action: str | None = Query(default=None, min_length=1, max_length=100),
    entity_type: str | None = Query(default=None, min_length=1, max_length=50),
    actor_user_id: UUID | None = None,
    current_user: AuthenticatedUser = Depends(get_current_user), #noqa
    service: AuditLogService = Depends(get_audit_log_service),  #noqa
):
    return await service.list_logs(
        current_user=current_user,
        page=page,
        page_size=page_size,
        action=action,
        entity_type=entity_type,
        actor_user_id=actor_user_id,
    )
