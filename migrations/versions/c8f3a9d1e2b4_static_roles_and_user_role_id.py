"""make roles static and add role_id to users

Revision ID: c8f3a9d1e2b4
Revises: a4c9f1e2b7d0
Create Date: 2026-12-18 15:30:00.000000
"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "c8f3a9d1e2b4"
down_revision: str | None = "a4c9f1e2b7d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


ROLE_PERMISSION_KEYS = {
    "admin": {
        "profile:read_own",
        "profile:update_own",
        "password:update_own",
        "users:read",
        "users:role:update",
        "users:status:update",
        "events:create",
        "events:edit_any",
        "events:cancel_any",
        "events:view_published",
        "bookings:create",
        "bookings:cancel_any",
        "reviews:create_if_booked",
        "reviews:reply_any",
        "reviews:manage_own",
        "reviews:manage_any",
        "notifications:view_own",
        "audit_logs:view",
    },
    "organizer": {
        "auth:register",
        "profile:read_own",
        "profile:update_own",
        "password:update_own",
        "events:create",
        "events:edit_own",
        "events:cancel_own",
        "events:view_published",
        "bookings:create",
        "bookings:cancel_own",
        "reviews:create_if_booked",
        "reviews:reply_on_own_event",
        "reviews:manage_own",
        "notifications:view_own",
    },
    "attendee": {
        "auth:register",
        "profile:read_own",
        "profile:update_own",
        "password:update_own",
        "events:view_published",
        "bookings:create",
        "bookings:cancel_own",
        "reviews:create_if_booked",
        "reviews:manage_own",
        "notifications:view_own",
    },
}


def upgrade() -> None:
    connection = op.get_bind()

    op.add_column("users", sa.Column("role_id", sa.Uuid(), nullable=True))

    users_table = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("role_id", sa.Uuid()),
    )
    old_roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("role_type", sa.String()),
        sa.column("user_id", sa.Uuid()),
    )
    role_permissions_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )
    permissions_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("permission_key", sa.String()),
    )

    existing_user_ids = connection.execute(sa.select(users_table.c.id)).scalars().all()
    existing_role_rows = connection.execute(
        sa.select(old_roles_table.c.user_id, old_roles_table.c.role_type)
    ).all()
    user_role_map = {row.user_id: row.role_type for row in existing_role_rows}

    connection.execute(role_permissions_table.delete())
    connection.execute(old_roles_table.delete())

    op.drop_index(
        "uq_roles_single_admin",
        table_name="roles",
        postgresql_where=sa.text("role_type = 'admin'"),
    )
    op.drop_index("ix_roles_user_id", table_name="roles")
    op.drop_constraint("roles_user_id_fkey", "roles", type_="foreignkey")
    op.drop_column("roles", "user_id")
    op.create_index(op.f("ix_roles_role_type"), "roles", ["role_type"], unique=True)

    static_roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("role_type", sa.String()),
    )
    role_ids = {role_type: uuid4() for role_type in ROLE_PERMISSION_KEYS}
    connection.execute(
        static_roles_table.insert(),
        [
            {"id": role_id, "role_type": role_type}
            for role_type, role_id in role_ids.items()
        ],
    )

    permission_rows = connection.execute(
        sa.select(permissions_table.c.id, permissions_table.c.permission_key)
    ).all()
    permission_id_by_key = {row.permission_key: row.id for row in permission_rows}

    rp_rows = [
        {
            "role_id": role_ids[role_type],
            "permission_id": permission_id_by_key[permission_key],
        }
        for role_type, permission_keys in ROLE_PERMISSION_KEYS.items()
        for permission_key in permission_keys
        if permission_key in permission_id_by_key
    ]
    if rp_rows:
        connection.execute(role_permissions_table.insert(), rp_rows)

    for user_id in existing_user_ids:
        role_type = user_role_map.get(user_id, "attendee")
        connection.execute(
            users_table.update()
            .where(users_table.c.id == user_id)
            .values(role_id=role_ids[role_type])
        )

    op.alter_column("users", "role_id", nullable=False)
    op.create_index(op.f("ix_users_role_id"), "users", ["role_id"], unique=False)
    op.create_foreign_key(
        "users_role_id_fkey",
        "users",
        "roles",
        ["role_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    connection = op.get_bind()

    users_table = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("role_id", sa.Uuid()),
    )
    static_roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("role_type", sa.String()),
    )
    role_permissions_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )
    permissions_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("permission_key", sa.String()),
    )

    user_role_rows = connection.execute(
        sa.select(users_table.c.id, static_roles_table.c.role_type).select_from(
            users_table.join(
                static_roles_table, users_table.c.role_id == static_roles_table.c.id
            )
        )
    ).all()

    op.drop_constraint("users_role_id_fkey", "users", type_="foreignkey")
    op.drop_index(op.f("ix_users_role_id"), table_name="users")
    op.drop_column("users", "role_id")

    connection.execute(role_permissions_table.delete())
    connection.execute(static_roles_table.delete())

    op.drop_index(op.f("ix_roles_role_type"), table_name="roles")
    op.add_column("roles", sa.Column("user_id", sa.Uuid(), nullable=True))

    old_roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("role_type", sa.String()),
        sa.column("user_id", sa.Uuid()),
    )
    permission_rows = connection.execute(
        sa.select(permissions_table.c.id, permissions_table.c.permission_key)
    ).all()
    permission_id_by_key = {row.permission_key: row.id for row in permission_rows}

    new_role_rows = []
    new_rp_rows = []
    for row in user_role_rows:
        role_id = uuid4()
        new_role_rows.append(
            {"id": role_id, "role_type": row.role_type, "user_id": row.id}
        )
        new_rp_rows.extend(
            {
                "role_id": role_id,
                "permission_id": permission_id_by_key[permission_key],
            }
            for permission_key in ROLE_PERMISSION_KEYS[row.role_type]
            if permission_key in permission_id_by_key
        )

    if new_role_rows:
        connection.execute(old_roles_table.insert(), new_role_rows)
    if new_rp_rows:
        connection.execute(role_permissions_table.insert(), new_rp_rows)

    op.alter_column("roles", "user_id", nullable=False)
    op.create_foreign_key(
        "roles_user_id_fkey",
        "roles",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_roles_user_id", "roles", ["user_id"], unique=True)
    op.create_index(
        "uq_roles_single_admin",
        "roles",
        ["role_type"],
        unique=True,
        postgresql_where=sa.text("role_type = 'admin'"),
    )
