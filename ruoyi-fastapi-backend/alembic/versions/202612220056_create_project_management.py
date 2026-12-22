"""create project management table, dictionaries and menu

Revision ID: 202612220056
Revises: 202612220055
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220056'
down_revision = '202612220055'
branch_labels = None
depends_on = None

PROJECT_TYPE_DICTS = [
    ('研发项目', '1', 1, 'primary'),
    ('每日冒烟测试', '2', 2, 'success'),
    ('常规测试', '3', 3, 'info'),
]

PROJECT_STATUS_DICTS = [
    ('待启动', '1', 1, 'info'),
    ('进行中', '2', 2, 'success'),
    ('已完成', '3', 3, 'primary'),
    ('已暂停', '4', 4, 'warning'),
]

BUTTON_PERMS = [
    ('项目新增', 'autotest:project:add'),
    ('项目修改', 'autotest:project:edit'),
    ('项目删除', 'autotest:project:remove'),
]


def _existing_tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _seed_dict(dict_name: str, dict_type: str, items: list[tuple]) -> None:
    op.execute(f"""
        INSERT INTO sys_dict_type
            (dict_name, dict_type, status, create_by, create_time, update_by, update_time, remark)
        SELECT '{dict_name}', '{dict_type}', '0', 'admin', CURRENT_TIMESTAMP,
               'admin', CURRENT_TIMESTAMP, '{dict_name}'
        WHERE NOT EXISTS (SELECT 1 FROM sys_dict_type WHERE dict_type = '{dict_type}')
    """)
    for label, value, sort_no, list_class in items:
        op.execute(f"""
            INSERT INTO sys_dict_data
                (dict_sort, dict_label, dict_value, dict_type, css_class, list_class,
                 is_default, status, create_by, create_time, update_by, update_time, remark)
            SELECT {sort_no}, '{label}', '{value}', '{dict_type}', '', '{list_class}',
                   'N', '0', 'admin', CURRENT_TIMESTAMP, 'admin', CURRENT_TIMESTAMP, '{dict_name}选项'
            WHERE NOT EXISTS (
                SELECT 1 FROM sys_dict_data WHERE dict_type = '{dict_type}' AND dict_value = '{value}'
            )
        """)


def upgrade() -> None:
    existing = _existing_tables()
    if 'testproject' not in existing:
        op.create_table(
            'testproject',
            sa.Column('p_sid', sa.String(50), primary_key=True),
            sa.Column('p_name', sa.String(200), nullable=False),
            sa.Column('p_sno', sa.String(100)),
            sa.Column('p_tree_sid', sa.String(50)),
            sa.Column('p_type', sa.String(20)),
            sa.Column('p_mode', sa.String(20)),
            sa.Column('p_manager', sa.String(500)),
            sa.Column('p_org', sa.String(200)),
            sa.Column('p_aim', sa.String(500)),
            sa.Column('p_desc', sa.String(500)),
            sa.Column('p_status', sa.String(20), server_default='1'),
            sa.Column('p_start_time', sa.Date()),
            sa.Column('p_end_time', sa.Date()),
            sa.Column('p_dev_name', sa.String(200)),
            sa.Column('p_dev_sno', sa.String(100)),
            sa.Column('p_dev_info', sa.String(500)),
            sa.Column('p_del', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_by', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_by', sa.String(50)),
            sa.Column('update_time', sa.DateTime()),
            comment='测试项目管理表',
        )
        op.create_index('idx_project_sno', 'testproject', ['p_sno'])
        op.create_index('idx_project_type', 'testproject', ['p_type'])
        op.create_index('idx_project_status', 'testproject', ['p_status'])

    _seed_dict('项目类型', 'autotest_project_type', PROJECT_TYPE_DICTS)
    _seed_dict('项目阶段', 'autotest_project_status', PROJECT_STATUS_DICTS)

    op.execute("""
        INSERT INTO sys_menu
            (menu_name, parent_id, order_num, path, component, query, route_name,
             is_frame, is_cache, menu_type, visible, status, perms, icon,
             create_by, create_time, update_by, update_time, remark)
        SELECT '项目管理', system_menu.menu_id, 10, 'project', 'system/project/index', '', 'SystemProject',
               1, 0, 'C', '0', '0', 'autotest:project:list', 'tree', 'admin', CURRENT_TIMESTAMP,
               'admin', CURRENT_TIMESTAMP, '项目管理菜单'
        FROM sys_menu system_menu
        WHERE system_menu.parent_id = 0 AND system_menu.path = 'system'
          AND NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'autotest:project:list')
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
            WHERE parent_menu.perms = 'autotest:project:list'
              AND NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = '{perm}')
        """)
    op.execute(f"""
        INSERT INTO sys_role_menu (role_id, menu_id)
        SELECT 1, menu_id
        FROM sys_menu
        WHERE perms IN ('autotest:project:list', {', '.join(f"'{perm}'" for _, perm in BUTTON_PERMS)})
          AND NOT EXISTS (
              SELECT 1 FROM sys_role_menu r
              WHERE r.role_id = 1 AND r.menu_id = sys_menu.menu_id
          )
    """)


def downgrade() -> None:
    perms = ', '.join(f"'{perm}'" for _, perm in [('autotest:project:list', 'autotest:project:list'), *BUTTON_PERMS])
    op.execute(f"DELETE FROM sys_role_menu WHERE menu_id IN (SELECT menu_id FROM sys_menu WHERE perms IN ({perms}))")
    op.execute(f"DELETE FROM sys_menu WHERE perms IN ({perms})")
    for dict_type in ('autotest_project_type', 'autotest_project_status'):
        op.execute(f"DELETE FROM sys_dict_data WHERE dict_type = '{dict_type}'")
        op.execute(f"DELETE FROM sys_dict_type WHERE dict_type = '{dict_type}'")
    if 'testproject' in _existing_tables():
        op.drop_table('testproject')
