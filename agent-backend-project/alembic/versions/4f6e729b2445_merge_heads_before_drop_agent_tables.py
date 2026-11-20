"""merge_heads_before_drop_agent_tables

Revision ID: 4f6e729b2445
Revises: 20260530_01, 42ec9800a62e
Create Date: 2026-06-11 17:07:56.147972

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4f6e729b2445'
down_revision: Union[str, None] = ('20260530_01', '42ec9800a62e')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
