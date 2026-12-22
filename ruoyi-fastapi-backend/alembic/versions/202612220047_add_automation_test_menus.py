"""add automation test menus

Revision ID: 202612220047
Revises: 202611190046
"""

from alembic import op

revision = '202612220047'
down_revision = '202611190046'
branch_labels = None
depends_on = None


TOP_MENU = {
    'name': '自动化测试',
    'path': 'automation-test',
    'icon': 'bug',
    'remark': '自动化测试目录',
}

SUB_MENUS = [
    ('函数管理', 'function', 'code', 'autotest:function:list'),
    ('场景管理', 'scenario', 'guide', 'autotest:scenario:list'),
    ('用例管理', 'case', 'list', 'autotest:case:list'),
    ('任务管理', 'task', 'job', 'autotest:task:list'),
    ('配置管理', 'config', 'system', 'autotest:config:list'),
    ('变量管理', 'variable', 'form', 'autotest:variable:list'),
    ('参数配置', 'param', 'edit', 'autotest:param:list'),
]


def upgrade() -> None:
    op.execute(f"""
        INSERT INTO sys_menu
            (menu_name, parent_id, order_num, path, component, query, route_name,
             is_frame, is_cache, menu_type, visible, status, perms, icon,
             create_by, create_time, update_by, update_time, remark)
        SELECT '{TOP_MENU['name']}', 0, 6, '{TOP_MENU['path']}', 'Layout', '', '',
               1, 0, 'M', '0', '0', '', '{TOP_MENU['icon']}', 'admin', CURRENT_TIMESTAMP,
               'admin', CURRENT_TIMESTAMP, '{TOP_MENU['remark']}'
        WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE path = '{TOP_MENU['path']}')
    """)
    for order_num, (menu_name, path, icon, perm) in enumerate(SUB_MENUS, start=1):
        op.execute(f"""
            INSERT INTO sys_menu
                (menu_name, parent_id, order_num, path, component, query, route_name,
                 is_frame, is_cache, menu_type, visible, status, perms, icon,
                 create_by, create_time, update_by, update_time, remark)
            SELECT '{menu_name}', menu_id, {order_num}, '{path}',
                   'automation-test/{path}/index', '', '', 1, 0, 'C', '0', '0', '{perm}', '{icon}',
                   'admin', CURRENT_TIMESTAMP, 'admin', CURRENT_TIMESTAMP, '{menu_name}菜单'
            FROM sys_menu
            WHERE path = '{TOP_MENU['path']}'
              AND parent_id = 0
              AND NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = '{perm}')
        """)
    op.execute(f"""
        INSERT INTO sys_role_menu (role_id, menu_id)
        SELECT 1, menu_id
        FROM sys_menu
        WHERE (path = '{TOP_MENU['path']}'
               OR perms IN ({', '.join(f"'{perm}'" for _, _, _, perm in SUB_MENUS)}))
          AND NOT EXISTS (
              SELECT 1 FROM sys_role_menu r
              WHERE r.role_id = 1 AND r.menu_id = sys_menu.menu_id
          )
    """)


def downgrade() -> None:
    op.execute(f"""
        DELETE FROM sys_role_menu
        WHERE menu_id IN (
            SELECT menu_id FROM sys_menu
            WHERE path = '{TOP_MENU['path']}'
               OR perms IN ({', '.join(f"'{perm}'" for _, _, _, perm in SUB_MENUS)})
        )
    """)
    op.execute(f"""
        DELETE FROM sys_menu
        WHERE path = '{TOP_MENU['path']}'
           OR perms IN ({', '.join(f"'{perm}'" for _, _, _, perm in SUB_MENUS)})
    """)
