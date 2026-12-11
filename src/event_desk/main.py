from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from src.event_desk.database.database import engine
from src.event_desk.routers.auth_routes import router as auth_router
from src.event_desk.routers.user_routes import admin_user_router, user_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="Event Desk API", version="0.1.0", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(admin_user_router)


def main():

    uvicorn.run("event_desk.main:app", host="127.0.0.1", port=8000)
