"""expand task step result step_type column

Revision ID: 202612220054
Revises: 202612220053
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220054'
down_revision = '202612220053'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        'task_exec_step_result',
        'step_type',
        existing_type=sa.SmallInteger(),
        type_=sa.Integer(),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        'task_exec_step_result',
        'step_type',
        existing_type=sa.Integer(),
        type_=sa.SmallInteger(),
        existing_nullable=True,
    )
