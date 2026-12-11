import logging
from uuid import UUID


logger = logging.getLogger(__name__)


async def send_notification(user_id: UUID, message: str) -> None:
    logger.info("Notification for user %s: %s", user_id, message)
