"""create variable management tables and menus

Revision ID: 202612220051
Revises: 202612220050
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220051'
down_revision = '202612220050'
branch_labels = None
depends_on = None

BUTTON_PERMS = [
    ('变量新增', 'autotest:variable:add'),
    ('变量修改', 'autotest:variable:edit'),
    ('变量删除', 'autotest:variable:remove'),
]

VARIABLE_TREE_NODES = [
    ('var-root', None, '测试项目-勿删', '517'),
    ('var-combo', 'var-root', '组合测试-自动化平台', '517'),
    ('var-dir', 'var-root', '变量目录', '517'),
    ('var-dir-child', 'var-dir', '变量目录', '517'),
    ('var-dir2', 'var-root', '变量目录2', '517'),
]


def _existing_tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing_tables = _existing_tables()
    if 'variable_tree' not in existing_tables:
        op.create_table(
            'variable_tree',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('parent_id', sa.String(50)),
            sa.Column('name', sa.String(500)),
            sa.Column('project_id', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.Column('update_by', sa.String(50)),
            comment='变量目录树',
        )
        op.create_index('idx_parent_id', 'variable_tree', ['parent_id'])
        op.create_index('idx_project_id', 'variable_tree', ['project_id'])

    if 'variable' not in existing_tables:
        op.create_table(
            'variable',
            sa.Column('var_id', sa.String(64), primary_key=True),
            sa.Column('var_node', sa.String(64)),
            sa.Column('var_name', sa.String(500)),
            sa.Column('var_value', sa.Text()),
            sa.Column('var_desc', sa.Text()),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('create_by', sa.String(64)),
            sa.Column('update_by', sa.String(64)),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('project_id', sa.String(64)),
            sa.Column('var_type', sa.String(20), server_default='String'),
            sa.UniqueConstraint('var_node', 'var_name', name='uk_variable_node_name'),
            comment='变量管理',
        )
        op.create_index('idx_var_node', 'variable', ['var_node'])
        op.create_index('idx_var_project_id', 'variable', ['project_id'])
        op.create_index('idx_var_name', 'variable', ['var_name'])

    for node_id, parent_id, name, project_id in VARIABLE_TREE_NODES:
        parent_sql = 'NULL' if parent_id is None else f"'{parent_id}'"
        op.execute(f"""
            INSERT INTO variable_tree
                (id, parent_id, name, project_id, create_time, update_time, create_by, update_by)
            SELECT '{node_id}', {parent_sql}, '{name}', '{project_id}',
                   CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'admin', 'admin'
            WHERE NOT EXISTS (SELECT 1 FROM variable_tree WHERE id = '{node_id}')
        """)

    for order_num, (menu_name, perm) in enumerate(BUTTON_PERMS, start=1):
        op.execute(f"""
            INSERT INTO sys_menu
                (menu_name, parent_id, order_num, path, component, query, route_name,
                 is_frame, is_cache, menu_type, visible, status, perms, icon,
                 create_by, create_time, update_by, update_time, remark)
            SELECT '{menu_name}', parent_menu.menu_id, {order_num}, '', '', '', '',
                   1, 0, 'F', '0', '0', '{perm}', '#', 'admin', CURRENT_TIMESTAMP,
                   'admin', CURRENT_TIMESTAMP, '{menu_name}按钮'
            FROM sys_menu parent_menu
            WHERE parent_menu.perms = 'autotest:variable:list'
              AND NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = '{perm}')
        """)
    op.execute(f"""
        INSERT INTO sys_role_menu (role_id, menu_id)
        SELECT 1, menu_id
        FROM sys_menu
        WHERE perms IN ({', '.join(f"'{perm}'" for _, perm in BUTTON_PERMS)})
          AND NOT EXISTS (
              SELECT 1 FROM sys_role_menu r
              WHERE r.role_id = 1 AND r.menu_id = sys_menu.menu_id
          )
    """)


def downgrade() -> None:
    perms = ', '.join(f"'{perm}'" for _, perm in BUTTON_PERMS)
    op.execute(f"""
        DELETE FROM sys_role_menu
        WHERE menu_id IN (SELECT menu_id FROM sys_menu WHERE perms IN ({perms}))
    """)
    op.execute(f"DELETE FROM sys_menu WHERE perms IN ({perms})")
    existing_tables = _existing_tables()
    for table_name in ('variable', 'variable_tree'):
        if table_name in existing_tables:
            op.drop_table(table_name)
