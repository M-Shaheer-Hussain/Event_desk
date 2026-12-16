"""scope_review_unique_constraint_to_active_rows

Revision ID: 7824e98e299e
Revises: 5cf80ddd9e35
Create Date: 2026-12-16 19:38:12.279447
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "7824e98e299e"
down_revision: Union[str, None] = "5cf80ddd9e35"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(op.f("uq_reviews_user_event"), "reviews", type_="unique")
    op.create_index(
        "uq_reviews_user_event_active",
        "reviews",
        ["user_id", "event_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_reviews_user_event_active",
        table_name="reviews",
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_unique_constraint(
        op.f("uq_reviews_user_event"),
        "reviews",
        ["user_id", "event_id"],
    )