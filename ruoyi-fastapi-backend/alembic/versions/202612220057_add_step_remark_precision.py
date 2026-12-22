"""add step remark and parameter precision

Revision ID: 202612220057
Revises: 202612220056
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220057'
down_revision = '202612220056'
branch_labels = None
depends_on = None


def _columns(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {column['name'] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if 'testcase_step_info' in tables and 'tcs_remark' not in _columns('testcase_step_info'):
        op.add_column('testcase_step_info', sa.Column('tcs_remark', sa.String(500)))
    if 'testcase_step_para' in tables and 'tcs_precision' not in _columns('testcase_step_para'):
        op.add_column('testcase_step_para', sa.Column('tcs_precision', sa.String(50)))


def downgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if 'testcase_step_para' in tables and 'tcs_precision' in _columns('testcase_step_para'):
        op.drop_column('testcase_step_para', 'tcs_precision')
    if 'testcase_step_info' in tables and 'tcs_remark' in _columns('testcase_step_info'):
        op.drop_column('testcase_step_info', 'tcs_remark')
