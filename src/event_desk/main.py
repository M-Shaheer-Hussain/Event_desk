import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.event_desk.core.config import settings
from src.event_desk.core.security import hash_password
from src.event_desk.database.database import AsyncSessionLocal, engine
from src.event_desk.models.permission import Permission
from src.event_desk.models.role import Role
from src.event_desk.models.role_permission import RolePermission
from src.event_desk.models.roles_enum import ROLE_PERMISSION_KEYS, UserRole
from src.event_desk.models.user import User
from src.event_desk.routers.audit_log_routes import audit_log_router
from src.event_desk.routers.auth_routes import router as auth_router
from src.event_desk.routers.booking_routes import booking_router
from src.event_desk.routers.category_routes import (
    admin_category_router,
    category_router,
)
from src.event_desk.routers.event_routes import event_router
from src.event_desk.routers.notification_routes import notification_router
from src.event_desk.routers.realtime_routes import realtime_router
from src.event_desk.routers.review_routes import review_router
from src.event_desk.routers.user_routes import admin_user_router, user_router
from src.event_desk.schemas.auth import validate_gmail
from src.event_desk.service.event_maintenance_service import EventMaintenanceService


def validate_bootstrap_password(password: str) -> None:
    requirements = (
        len(password) >= 8,
        any(char.islower() for char in password),
        any(char.isupper() for char in password),
        any(char.isdigit() for char in password),
        any(not char.isalnum() and not char.isspace() for char in password),
    )
    if not all(requirements):
        raise RuntimeError(
            "ADMIN_PASSWORD must be at least 8 characters and include lowercase, "
            "uppercase, numeric, and special characters."
        )


async def initialize_admin() -> None:
    async with AsyncSessionLocal() as session:
        admin_roles = await session.scalars(
            select(Role).where(Role.role_type == UserRole.ADMIN.value)
        )
        existing_admin_roles = admin_roles.all()
        if len(existing_admin_roles) > 1:
            raise RuntimeError("More than one admin account exists in the database.")
        if existing_admin_roles:
            return

        try:
            admin_email = validate_gmail(settings.ADMIN_EMAIL)
        except ValueError as exc:
            raise RuntimeError("ADMIN_EMAIL must be a valid @gmail.com address.") from exc
        validate_bootstrap_password(settings.ADMIN_PASSWORD)

        permission_rows = await session.scalars(
            select(Permission).where(
                Permission.permission_key.in_(
                    ROLE_PERMISSION_KEYS[UserRole.ADMIN]
                )
            )
        )
        permissions = permission_rows.all()
        if len(permissions) != len(ROLE_PERMISSION_KEYS[UserRole.ADMIN]):
            raise RuntimeError(
                "Admin permissions are missing. Apply the latest Alembic migrations."
            )

        user_result = await session.scalars(
            select(User)
            .where(User.email == admin_email)
            .options(selectinload(User.role))
        )
        user = user_result.one_or_none()
        hashed_password = await hash_password(settings.ADMIN_PASSWORD)
        admin_role_permissions = [
            RolePermission(permission=permission) for permission in permissions
        ]

        if user is None:
            user = User(
                full_name="admin",
                email=admin_email,
                hashed_password=hashed_password,
                is_active=True,
                role=Role(
                    role_type=UserRole.ADMIN.value,
                    role_permissions=admin_role_permissions,
                ),
            )
            session.add(user)
        else:
            user.full_name = "admin"
            user.hashed_password = hashed_password
            user.is_active = True
            user.deleted_at = None
            if user.role is None:
                user.role = Role(
                    role_type=UserRole.ADMIN.value,
                    role_permissions=admin_role_permissions,
                )
            else:
                user.role.role_type = UserRole.ADMIN.value
                user.role.role_permissions = admin_role_permissions

        await session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    maintenance_task = None
    try:
        await initialize_admin()
        maintenance_task = asyncio.create_task(
            EventMaintenanceService().run_periodically(),
            name="event-maintenance",
        )
        yield
    finally:
        if maintenance_task is not None:
            maintenance_task.cancel()
            await asyncio.gather(maintenance_task, return_exceptions=True)
        await engine.dispose()


app = FastAPI(title="Event Desk API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(audit_log_router)
app.include_router(user_router)
app.include_router(admin_user_router)
app.include_router(category_router)
app.include_router(admin_category_router)
app.include_router(event_router)
app.include_router(realtime_router)
app.include_router(booking_router)
app.include_router(review_router)
app.include_router(notification_router)


def main():

    uvicorn.run("event_desk.main:app", host="127.0.0.1", port=8000)
