"""create automation test function tables and seed function tree

Revision ID: 202612220049
Revises: 202612220048
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220049'
down_revision = '202612220048'
branch_labels = None
depends_on = None

BUTTON_PERMS = [
    ('函数新增', 'autotest:function:add'),
    ('函数修改', 'autotest:function:edit'),
    ('函数删除', 'autotest:function:remove'),
    ('函数复制', 'autotest:function:copy'),
    ('函数标签', 'autotest:function:tag'),
    ('函数AI生成', 'autotest:function:ai'),
]

TREE_NODES = [
    ('517', None, '冒烟测试项目', '517'),
    ('node-web', '517', 'web', '517'),
    ('node-web-data', 'node-web', '数据准备', '517'),
    ('node-web-system', 'node-web', '系统', '517'),
    ('node-pc', '517', 'pc', '517'),
    ('node-pc-demo', 'node-pc', 'demo', '517'),
    ('node-pc-tools', 'node-pc', '基础工具', '517'),
    ('node-pc-ops', 'node-pc', '系统操作', '517'),
    ('node-app', '517', 'app', '517'),
    ('node-app-test', 'node-app', 'test', '517'),
    ('node-app-biz', 'node-app', '业务函数', '517'),
]


def _existing_tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _create_function_tables(existing_tables: set[str]) -> None:
    if 'custom_function' not in existing_tables:
        op.create_table(
            'custom_function',
            sa.Column('id', sa.String(100), primary_key=True),
            sa.Column('cus_name', sa.String(200)),
            sa.Column('cus_name_zh', sa.String(500)),
            sa.Column('cus_node', sa.String(50)),
            sa.Column('cus_type', sa.Integer()),
            sa.Column('cus_desc', sa.Text()),
            sa.Column('cus_is_step', sa.String(50)),
            sa.Column('cus_language_type', sa.Integer()),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.Column('update_by', sa.String(50)),
            sa.Column('cus_code_block', sa.Text()),
            sa.Column('cus_stage', sa.String(50)),
            sa.Column('cus_is_sync', sa.SmallInteger(), server_default='0'),
            sa.Column('cus_project_id', sa.String(50)),
            sa.Column('is_delete', sa.SmallInteger(), server_default='0'),
            sa.Column('atf_func_id', sa.String(100)),
            sa.Column('is_step_function', sa.SmallInteger(), server_default='0'),
            sa.Column('func_type', sa.String(100)),
            sa.Column('OLD_FUNC_ID', sa.String(100)),
            sa.Column('system_name', sa.String(200)),
            comment='自动化测试函数表',
        )
        op.create_index('idx_function_node', 'custom_function', ['cus_node'])
        op.create_index('idx_function_project', 'custom_function', ['cus_project_id'])
        op.create_index('idx_function_name', 'custom_function', ['cus_name'])
        op.create_index('idx_function_delete', 'custom_function', ['is_delete'])

    if 'custom_function_tree' not in existing_tables:
        op.create_table(
            'custom_function_tree',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('parent_id', sa.String(50)),
            sa.Column('name', sa.String(500)),
            sa.Column('project_id', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.Column('update_by', sa.String(50)),
            sa.Column('pkname', sa.String(200)),
            sa.Column('atsync', sa.SmallInteger(), nullable=False, server_default='0'),
            comment='自动化测试函数目录树',
        )
        op.create_index('idx_tree_parent', 'custom_function_tree', ['parent_id'])
        op.create_index('idx_tree_project', 'custom_function_tree', ['project_id'])

    if 'custom_function_param' not in existing_tables:
        op.create_table(
            'custom_function_param',
            sa.Column('cus_in_para_sid', sa.String(100), primary_key=True),
            sa.Column('cus_fun_sid', sa.String(100), nullable=False),
            sa.Column('cus_para_name', sa.String(500)),
            sa.Column('cus_para_type', sa.String(100)),
            sa.Column('cus_para_sort', sa.Integer()),
            sa.Column('cus_para_io_type', sa.String(100)),
            sa.Column('cus_para_desc', sa.String(50)),
            sa.Column('cus_para_name_zh', sa.String(500)),
            sa.Column('cus_para_length', sa.String(50)),
            sa.Column('cus_para_enum', sa.String(500)),
            sa.Column('cus_para_default_value', sa.String(4500)),
            sa.Column('cus_para_required', sa.SmallInteger()),
            sa.Column('cus_control_type', sa.String(50)),
            sa.Column('OLD_CUS_PARA_ID', sa.String(100)),
            comment='自动化测试函数参数配置表',
        )
        op.create_index('idx_cus_fun_sid', 'custom_function_param', ['cus_fun_sid'])
        op.create_index('idx_old_cus_para_id', 'custom_function_param', ['OLD_CUS_PARA_ID'])
        op.create_index('idx_param_sort', 'custom_function_param', ['cus_fun_sid', 'cus_para_io_type', 'cus_para_sort'])

    if 'custom_function_tag' not in existing_tables:
        op.create_table(
            'custom_function_tag',
            sa.Column('id', sa.String(100), primary_key=True),
            sa.Column('function_id', sa.String(100), nullable=False),
            sa.Column('tag_name', sa.String(100), nullable=False),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.UniqueConstraint('function_id', 'tag_name', name='uk_custom_function_tag'),
            comment='自动化测试函数标签表',
        )
        op.create_index('idx_function_tag_function', 'custom_function_tag', ['function_id'])


def _seed_tree_and_buttons() -> None:
    for node_id, parent_id, name, project_id in TREE_NODES:
        parent_sql = 'NULL' if parent_id is None else f"'{parent_id}'"
        op.execute(f"""
            INSERT INTO custom_function_tree
                (id, parent_id, name, project_id, pkname, atsync, create_time, update_time, create_by, update_by)
            SELECT '{node_id}', {parent_sql}, '{name}', '{project_id}', '', 0,
                   CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'admin', 'admin'
            WHERE NOT EXISTS (SELECT 1 FROM custom_function_tree WHERE id = '{node_id}')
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
            WHERE parent_menu.perms = 'autotest:function:list'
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


def upgrade() -> None:
    _create_function_tables(_existing_tables())
    _seed_tree_and_buttons()


def downgrade() -> None:
    perms = ', '.join(f"'{perm}'" for _, perm in BUTTON_PERMS)
    op.execute(f"""
        DELETE FROM sys_role_menu
        WHERE menu_id IN (SELECT menu_id FROM sys_menu WHERE perms IN ({perms}))
    """)
    op.execute(f"DELETE FROM sys_menu WHERE perms IN ({perms})")
    existing_tables = _existing_tables()
    for table_name in ('custom_function_tag', 'custom_function_param', 'custom_function_tree', 'custom_function'):
        if table_name in existing_tables:
            op.drop_table(table_name)
