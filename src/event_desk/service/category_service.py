from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.dependencies.auth_dependencies import AuthenticatedUser
from src.event_desk.models.category import Category
from src.event_desk.repositories.category_repo import CategoryRepository
from src.event_desk.schemas.events import (
    CategoryCreateRequest,
    CategoryUpdateRequest,
)
from src.event_desk.service.audit_log_service import record_audit


class CategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = CategoryRepository(session)

    async def list_categories(self, include_deleted: bool = False) -> list[Category]:
        return await self.repo.list_categories(include_deleted=include_deleted)

    async def create_category(
        self, current_user: AuthenticatedUser, payload: CategoryCreateRequest
    ) -> Category:
        if await self.repo.get_by_name(payload.name) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A category with this name already exists",
            )

        category = Category(name=payload.name, description=payload.description)
        self.session.add(category)
        try:
            await self.session.flush()
            record_audit(
                self.session,
                current_user,
                "category.created",
                "category",
                category.id,
                {"name": category.name},
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A category with this name already exists",
            ) from exc
        return category

    async def update_category(
        self,
        current_user: AuthenticatedUser,
        category_id: UUID,
        payload: CategoryUpdateRequest,
    ) -> Category:
        category = await self._get_active_category(category_id)
        changed_fields: list[str] = []
        if payload.name is not None:
            existing_category = await self.repo.get_by_name(payload.name)
            if existing_category is not None and existing_category.id != category.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A category with this name already exists",
                )
            if payload.name != category.name:
                category.name = payload.name
                changed_fields.append("name")
        if (
            "description" in payload.model_fields_set
            and payload.description != category.description
        ):
            category.description = payload.description
            changed_fields.append("description")

        if changed_fields:
            record_audit(
                self.session,
                current_user,
                "category.updated",
                "category",
                category.id,
                {"name": category.name, "updated_fields": changed_fields},
            )

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A category with this name already exists",
            ) from exc
        return category

    async def delete_category(
        self, current_user: AuthenticatedUser, category_id: UUID
    ) -> None:
        category = await self._get_active_category(category_id, for_update=True)
        if await self.repo.has_active_events(category_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a category that is assigned to active events",
            )
        category.deleted_at = datetime.now(UTC)
        record_audit(
            self.session,
            current_user,
            "category.deleted",
            "category",
            category.id,
            {"name": category.name},
        )
        await self.session.commit()

    async def _get_active_category(
        self, category_id: UUID, for_update: bool = False
    ) -> Category:
        category = await self.repo.get_active_by_id(
            category_id, for_update=for_update
        )
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found",
            )
        return category