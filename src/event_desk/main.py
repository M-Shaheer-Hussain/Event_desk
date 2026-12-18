import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from src.event_desk.core.config import settings
from src.event_desk.core.security import configure_cors
from src.event_desk.database.database import engine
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
from src.event_desk.service.event_maintenance_service import EventMaintenanceService
from src.event_desk.service.user_service import UserService


@asynccontextmanager
async def lifespan(app: FastAPI):
    maintenance_task = None
    try:
        await UserService.initialize_admin()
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


app = FastAPI(title=settings.APP_TITLE, version=settings.APP_VERSION, lifespan=lifespan)
configure_cors(app)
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
