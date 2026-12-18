"""Clarify the scope of the user status permission."""

from alembic import op
import sqlalchemy as sa

revision = "d1e2f3a4b5c6"
down_revision = "c8f3a9d1e2b4"
branch_labels = None
depends_on = None


NEW_DESCRIPTION = "Activate/deactivate, soft-delete, and restore user accounts"
OLD_DESCRIPTION = "Activate or deactivate an account"


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE permissions "
            "SET description = :description "
            "WHERE permission_key = :permission_key"
        ),
        {
            "description": NEW_DESCRIPTION,
            "permission_key": "users:status:update",
        },
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE permissions "
            "SET description = :description "
            "WHERE permission_key = :permission_key"
        ),
        {
            "description": OLD_DESCRIPTION,
            "permission_key": "users:status:update",
        },
    )
