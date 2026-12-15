import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from src.event_desk.core.config import settings
from src.event_desk.database.database import Base
from src.event_desk.models.audit_log import AuditLog  # noqa: F401
from src.event_desk.models.booking import Booking  # noqa: F401
from src.event_desk.models.category import Category  # noqa: F401
from src.event_desk.models.event import Event  # noqa: F401
from src.event_desk.models.notification import Notification  # noqa: F401
from src.event_desk.models.permission import Permission  # noqa: F401
from src.event_desk.models.refresh_token import RefreshToken  # noqa: F401
from src.event_desk.models.review import Review  # noqa: F401
from src.event_desk.models.review_reply import ReviewReply  # noqa: F401
from src.event_desk.models.role import Role  # noqa: F401
from src.event_desk.models.role_permission import RolePermission  # noqa: F401
from src.event_desk.models.tag import Tag  # noqa: F401
from src.event_desk.models.user import User  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
