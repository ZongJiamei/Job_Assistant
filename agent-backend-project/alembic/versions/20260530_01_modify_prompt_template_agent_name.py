"""修改提示词模板表：agent_name允许为NULL，支持公共模板

Revision ID: 20260530_01
Revises: cb81fcd95403
Create Date: 2026-05-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '20260530_01'
down_revision: Union[str, None] = 'cb81fcd95403'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column('prompt_templates', 'agent_name',
               existing_type=mysql.VARCHAR(length=64),
               nullable=True,
               comment='智能体名称，公共模板此字段为空',
               existing_comment='智能体名称')


def downgrade() -> None:
    op.alter_column('prompt_templates', 'agent_name',
               existing_type=mysql.VARCHAR(length=64),
               nullable=False,
               comment='智能体名称',
               existing_comment='智能体名称，公共模板此字段为空')
