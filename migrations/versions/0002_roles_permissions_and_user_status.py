"""Add role-based permissions and soft-delete user state.

Revision ID: 0002_roles_permissions
Revises: 0001_auth_tables
"""

from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "0002_roles_permissions"
down_revision = "0001_auth_tables"
branch_labels = None
depends_on = None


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

PERMISSION_DESCRIPTIONS = {
    "auth:register": "Register a non-admin account",
    "profile:read_own": "View own profile",
    "profile:update_own": "Update own profile",
    "password:update_own": "Change own password",
    "users:read": "View all user accounts",
    "users:role:update": "Change another user's role",
    "users:status:update": "Activate or deactivate an account",
    "events:create": "Create an event",
    "events:edit_own": "Edit an event owned by the organizer",
    "events:cancel_own": "Cancel an event owned by the organizer",
    "events:edit_any": "Edit any event",
    "events:cancel_any": "Cancel any event",
    "events:view_published": "View published events",
    "bookings:create": "Book tickets for an event",
    "bookings:cancel_own": "Cancel own booking",
    "bookings:cancel_any": "Cancel any booking",
    "reviews:create_if_booked": "Review an event the user booked",
    "reviews:reply_on_own_event": "Reply to reviews on own events",
    "reviews:reply_any": "Reply to any review",
    "reviews:manage_own": "Edit or delete own reviews",
    "reviews:manage_any": "Edit or delete any review",
    "notifications:view_own": "View own notifications",
    "audit_logs:view": "View audit logs",
}


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.add_column(
        "users", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True)
    )

    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("role_type", sa.String(length=20), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "role_type IN ('admin', 'organizer', 'attendee')",
            name="ck_roles_role_type",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_roles_user_id", "roles", ["user_id"], unique=True)

    op.create_table(
        "permissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("permission_key", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_permissions_permission_key",
        "permissions",
        ["permission_key"],
        unique=True,
    )

    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("permission_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("role_id", "permission_id"),
    )

    connection = op.get_bind()
    permission_ids = {
        permission_key: uuid4() for permission_key in PERMISSION_DESCRIPTIONS
    }
    permissions_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("permission_key", sa.String()),
        sa.column("description", sa.String()),
    )
    connection.execute(
        permissions_table.insert(),
        [
            {
                "id": permission_id,
                "permission_key": permission_key,
                "description": PERMISSION_DESCRIPTIONS[permission_key],
            }
            for permission_key, permission_id in permission_ids.items()
        ],
    )

    users_table = sa.table("users", sa.column("id", sa.Uuid()))
    roles_table = sa.table(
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

    existing_user_ids = connection.execute(sa.select(users_table.c.id)).scalars().all()
    association_rows = []
    for user_id in existing_user_ids:
        role_id = uuid4()
        connection.execute(
            roles_table.insert().values(
                id=role_id, role_type="attendee", user_id=user_id
            )
        )
        association_rows.extend(
            {
                "role_id": role_id,
                "permission_id": permission_ids[permission_key],
            }
            for permission_key in ROLE_PERMISSION_KEYS["attendee"]
        )

    if association_rows:
        connection.execute(role_permissions_table.insert(), association_rows)


def downgrade() -> None:
    op.drop_table("role_permissions")
    op.drop_index("ix_permissions_permission_key", table_name="permissions")
    op.drop_table("permissions")
    op.drop_index("ix_roles_user_id", table_name="roles")
    op.drop_table("roles")
    op.drop_column("users", "deleted_at")
    op.drop_column("users", "is_active")
