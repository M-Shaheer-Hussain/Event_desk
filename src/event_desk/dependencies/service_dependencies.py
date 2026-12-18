from collections.abc import Callable
from typing import TypeVar

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.event_desk.database.database import get_db_session

ServiceT = TypeVar("ServiceT")


def service_dependency(service_factory: Callable[[AsyncSession], ServiceT],) -> Callable[..., ServiceT]:    #noqa
    def get_service(
        session: AsyncSession = Depends(get_db_session),  # noqa: B008
    ) -> ServiceT:
        return service_factory(session)

    return get_service
