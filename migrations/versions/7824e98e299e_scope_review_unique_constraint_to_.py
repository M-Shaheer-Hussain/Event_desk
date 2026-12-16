"""scope_review_unique_constraint_to_active_rows

Revision ID: 7824e98e299e
Revises: 5cf80ddd9e35
Create Date: 2026-12-16 19:38:12.279447
"""

from typing import Sequence, Union  #noqa

import sqlalchemy as sa
from alembic import op

revision: str = "7824e98e299e"
down_revision: Union[str, None] = "5cf80ddd9e35"    #noqa
branch_labels: Union[str, Sequence[str], None] = None   #noqa
depends_on: Union[str, Sequence[str], None] = None  #noqa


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