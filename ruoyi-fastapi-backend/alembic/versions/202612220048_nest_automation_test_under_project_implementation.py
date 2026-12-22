"""nest automation test under project implementation menu

Revision ID: 202612220048
Revises: 202612220047
"""

from alembic import op

revision = '202612220048'
down_revision = '202612220047'
branch_labels = None
depends_on = None

TOP_MENU_NAME = '项目实施'
TOP_MENU_PATH = 'project-implementation'
AUTOTEST_MENU_NAME = '自动化测试'
AUTOTEST_MENU_PATH = 'automation-test'
SUB_MENU_PERMS = [
    'autotest:function:list',
    'autotest:scenario:list',
    'autotest:case:list',
    'autotest:task:list',
    'autotest:config:list',
    'autotest:variable:list',
    'autotest:param:list',
]


def upgrade() -> None:
    op.execute(f"""
        INSERT INTO sys_menu
            (menu_name, parent_id, order_num, path, component, query, route_name,
             is_frame, is_cache, menu_type, visible, status, perms, icon,
             create_by, create_time, update_by, update_time, remark)
        SELECT '{TOP_MENU_NAME}', 0, 6, '{TOP_MENU_PATH}', 'Layout', '', '',
               1, 0, 'M', '0', '0', '', 'build', 'admin', CURRENT_TIMESTAMP,
               'admin', CURRENT_TIMESTAMP, '项目实施目录'
        WHERE NOT EXISTS (
            SELECT 1 FROM sys_menu WHERE parent_id = 0 AND menu_name = '{TOP_MENU_NAME}'
        )
    """)
    op.execute(f"""
        UPDATE sys_menu
        SET parent_id = (
                SELECT menu_id FROM (
                    SELECT menu_id FROM sys_menu
                    WHERE parent_id = 0 AND menu_name = '{TOP_MENU_NAME}'
                    ORDER BY menu_id LIMIT 1
                ) parent_menu
            ),
            component = 'ParentView',
            menu_type = 'M',
            order_num = 1,
            update_by = 'admin',
            update_time = CURRENT_TIMESTAMP
        WHERE path = '{AUTOTEST_MENU_PATH}' AND menu_name = '{AUTOTEST_MENU_NAME}'
    """)
    op.execute(f"""
        UPDATE sys_menu
        SET parent_id = (
                SELECT menu_id FROM (
                    SELECT menu_id FROM sys_menu
                    WHERE path = '{AUTOTEST_MENU_PATH}' AND menu_name = '{AUTOTEST_MENU_NAME}'
                    ORDER BY menu_id LIMIT 1
                ) autotest_menu
            ),
            update_by = 'admin',
            update_time = CURRENT_TIMESTAMP
        WHERE perms IN ({', '.join(f"'{perm}'" for perm in SUB_MENU_PERMS)})
    """)
    op.execute(f"""
        INSERT INTO sys_role_menu (role_id, menu_id)
        SELECT 1, menu_id
        FROM sys_menu
        WHERE (
            (parent_id = 0 AND menu_name = '{TOP_MENU_NAME}')
            OR path = '{AUTOTEST_MENU_PATH}'
            OR perms IN ({', '.join(f"'{perm}'" for perm in SUB_MENU_PERMS)})
        )
          AND NOT EXISTS (
            SELECT 1 FROM sys_role_menu r
            WHERE r.role_id = 1 AND r.menu_id = sys_menu.menu_id
        )
    """)


def downgrade() -> None:
    op.execute(f"""
        UPDATE sys_menu
        SET parent_id = 0,
            component = 'Layout',
            order_num = 6,
            update_by = 'admin',
            update_time = CURRENT_TIMESTAMP
        WHERE path = '{AUTOTEST_MENU_PATH}' AND menu_name = '{AUTOTEST_MENU_NAME}'
    """)
    op.execute(f"""
        DELETE FROM sys_role_menu
        WHERE menu_id IN (
            SELECT menu_id FROM sys_menu
            WHERE parent_id = 0 AND menu_name = '{TOP_MENU_NAME}'
              AND NOT EXISTS (SELECT 1 FROM sys_menu child WHERE child.parent_id = sys_menu.menu_id)
        )
    """)
    op.execute(f"""
        DELETE FROM sys_menu
        WHERE parent_id = 0 AND menu_name = '{TOP_MENU_NAME}'
          AND NOT EXISTS (SELECT 1 FROM sys_menu child WHERE child.parent_id = sys_menu.menu_id)
    """)
