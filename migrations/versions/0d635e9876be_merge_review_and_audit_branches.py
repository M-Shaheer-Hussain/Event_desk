"""merge review and audit branches

Revision ID: 0d635e9876be
Revises: 7824e98e299e, b3ae202ea1de
Create Date: 2026-12-17 03:49:43.022310
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0d635e9876be'
down_revision: Union[str, None] = ('7824e98e299e', 'b3ae202ea1de')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
