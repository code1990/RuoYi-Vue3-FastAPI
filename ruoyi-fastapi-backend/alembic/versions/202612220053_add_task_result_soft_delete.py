"""add is_delete columns to task execution child tables

Revision ID: 202612220053
Revises: 202612220052
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220053'
down_revision = '202612220052'
branch_labels = None
depends_on = None

TARGET_TABLES = [
    'task_exec_set_result',
    'task_exec_case_result',
    'task_exec_step_result',
    'task_alarm',
]


def _existing_columns(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {column['name'] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    for table_name in TARGET_TABLES:
        columns = _existing_columns(table_name)
        if columns and 'is_delete' not in columns:
            op.add_column(
                table_name,
                sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            )


def downgrade() -> None:
    for table_name in TARGET_TABLES:
        columns = _existing_columns(table_name)
        if 'is_delete' in columns:
            op.drop_column(table_name, 'is_delete')
