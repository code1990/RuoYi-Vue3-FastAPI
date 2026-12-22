"""create testcase and testset management tables

Revision ID: 202612220055
Revises: 202612220054
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220055'
down_revision = '202612220054'
branch_labels = None
depends_on = None

BUTTON_PERMS = [
    ('用例新增', 'autotest:case:add'),
    ('用例修改', 'autotest:case:edit'),
    ('用例删除', 'autotest:case:remove'),
    ('用例复制', 'autotest:case:copy'),
    ('用例标签', 'autotest:case:tag'),
    ('用例执行', 'autotest:case:execute'),
]

CASE_TREE_NODES = [
    ('case-root', None, '冒烟测试项目', '517'),
    ('case-warehouse', 'case-root', '电子仓单', '517'),
    ('case-market', 'case-warehouse', '行情系统', '517'),
]


def _existing_tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing = _existing_tables()
    if 'testcase_tree' not in existing:
        op.create_table(
            'testcase_tree',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('parent_id', sa.String(50)),
            sa.Column('name', sa.String(500)),
            sa.Column('project_id', sa.String(50)),
            sa.Column('pkname', sa.String(200)),
            sa.Column('atfsync', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.Column('update_by', sa.String(50)),
            comment='用例目录树',
        )
        op.create_index('idx_case_tree_parent', 'testcase_tree', ['parent_id'])
        op.create_index('idx_case_tree_project', 'testcase_tree', ['project_id'])

    if 'testcase' not in existing:
        op.create_table(
            'testcase',
            sa.Column('tc_sid', sa.String(50), primary_key=True),
            sa.Column('tc_tree_node', sa.String(50)),
            sa.Column('tc_path', sa.String(500)),
            sa.Column('tc_path_txt', sa.String(1000)),
            sa.Column('tc_sno', sa.String(100)),
            sa.Column('tc_name', sa.String(500), nullable=False),
            sa.Column('tc_desc', sa.Text()),
            sa.Column('tc_type', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('tc_status', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('tc_priority_type', sa.String(20)),
            sa.Column('tc_transaction_type', sa.String(50)),
            sa.Column('group_status', sa.String(50)),
            sa.Column('exec_mark', sa.String(50)),
            sa.Column('system_name', sa.String(200)),
            sa.Column('is_function_change', sa.String(500)),
            sa.Column('atf_case_sid', sa.String(100)),
            sa.Column('mc_sid', sa.String(100)),
            sa.Column('mc_no', sa.String(100)),
            sa.Column('tc_tags', sa.String(500)),
            sa.Column('step_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('project_id', sa.String(50)),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_by', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_by', sa.String(50)),
            sa.Column('update_time', sa.DateTime()),
            comment='测试用例主表',
        )
        op.create_index('idx_case_tree_node', 'testcase', ['tc_tree_node'])
        op.create_index('idx_case_name', 'testcase', ['tc_name'])
        op.create_index('idx_case_delete', 'testcase', ['is_delete'])

    if 'testcase_step_info' not in existing:
        op.create_table(
            'testcase_step_info',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('tcs_case_sid', sa.String(50), nullable=False),
            sa.Column('tcs_ext_id', sa.String(100)),
            sa.Column('tcs_name', sa.String(500)),
            sa.Column('tcs_type', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('tcs_sort', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('tcs_sort_str', sa.String(20)),
            sa.Column('tcs_is_enable', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            comment='用例步骤信息表',
        )
        op.create_index('idx_step_case_sid', 'testcase_step_info', ['tcs_case_sid'])

    if 'testcase_step_para' not in existing:
        op.create_table(
            'testcase_step_para',
            sa.Column('tcs_sid', sa.String(50), primary_key=True),
            sa.Column('tcs_case_info_id', sa.String(50), nullable=False),
            sa.Column('tcs_para_name', sa.String(500)),
            sa.Column('tcs_data_req', sa.Text()),
            sa.Column('tcs_expectation', sa.Text()),
            sa.Column('tcs_function_para_id', sa.String(100)),
            sa.Column('tcs_io_type', sa.String(20)),
            sa.Column('tcs_operator', sa.String(50)),
            sa.Column('tcs_control_type', sa.String(50)),
            sa.Column('tcs_sync', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_time', sa.DateTime()),
            comment='用例步骤参数表',
        )
        op.create_index('idx_step_para_info_id', 'testcase_step_para', ['tcs_case_info_id'])

    if 'testcase_file' not in existing:
        op.create_table(
            'testcase_file',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('testcase_id', sa.String(50), nullable=False),
            sa.Column('file_id', sa.String(100)),
            sa.Column('debug_type', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('create_time', sa.DateTime()),
            comment='用例文件关联表',
        )
        op.create_index('idx_case_file_case_id', 'testcase_file', ['testcase_id'])

    if 'testset' not in existing:
        op.create_table(
            'testset',
            sa.Column('ts_sid', sa.String(50), primary_key=True),
            sa.Column('ts_prj_sid', sa.String(50)),
            sa.Column('ts_name', sa.String(500), nullable=False),
            sa.Column('ts_desc', sa.Text()),
            sa.Column('ts_level', sa.String(20)),
            sa.Column('ts_case_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('ts_source', sa.String(20), nullable=False, server_default='1'),
            sa.Column('ts_has_ui_case', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_by', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_by', sa.String(50)),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            comment='执行集主表',
        )
        op.create_index('idx_testset_project', 'testset', ['ts_prj_sid'])
        op.create_index('idx_testset_name', 'testset', ['ts_name'])

    if 'testcaseinset' not in existing:
        op.create_table(
            'testcaseinset',
            sa.Column('tcis_sid', sa.String(50), primary_key=True),
            sa.Column('tcis_set_sid', sa.String(50), nullable=False),
            sa.Column('tcis_exec_sid', sa.String(50)),
            sa.Column('tcis_case_sid', sa.String(50), nullable=False),
            sa.Column('tcis_req_sid', sa.String(50)),
            sa.Column('tcis_sort', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('tcis_result_flag', sa.String(20)),
            sa.Column('deleted', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('create_time', sa.DateTime()),
            comment='执行集关联用例表',
        )
        op.create_index('idx_cis_set_sid', 'testcaseinset', ['tcis_set_sid'])
        op.create_index('idx_cis_case_sid', 'testcaseinset', ['tcis_case_sid'])

    if 'testrunapply' not in existing:
        op.create_table(
            'testrunapply',
            sa.Column('sid', sa.String(50), primary_key=True),
            sa.Column('testrunno', sa.String(100)),
            sa.Column('name', sa.String(500)),
            sa.Column('status', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('starttime', sa.DateTime()),
            sa.Column('endtime', sa.DateTime()),
            sa.Column('cost_time', sa.Integer()),
            sa.Column('scenariomum', sa.Integer()),
            sa.Column('processnum', sa.Integer()),
            sa.Column('testcasenum', sa.Integer()),
            sa.Column('resourcedemand_minrunner', sa.Integer()),
            sa.Column('resourcedemand_maxrunner', sa.Integer()),
            sa.Column('lock_flag', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('tra_lock', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('tra_emailid', sa.String(100)),
            sa.Column('tra_smsid', sa.String(100)),
            sa.Column('agent', sa.String(1000)),
            sa.Column('env_id', sa.String(50)),
            sa.Column('project_id', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            comment='任务执行记录表',
        )
        op.create_index('idx_runapply_status', 'testrunapply', ['status'])
        op.create_index('idx_runapply_starttime', 'testrunapply', ['starttime'])

    for node_id, parent_id, name, project_id in CASE_TREE_NODES:
        parent_sql = 'NULL' if parent_id is None else f"'{parent_id}'"
        op.execute(f"""
            INSERT INTO testcase_tree
                (id, parent_id, name, project_id, pkname, atfsync, create_time, update_time, create_by, update_by)
            SELECT '{node_id}', {parent_sql}, '{name}', '{project_id}', '', 0,
                   CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'admin', 'admin'
            WHERE NOT EXISTS (SELECT 1 FROM testcase_tree WHERE id = '{node_id}')
        """)

    if 'test_exec_set' in _existing_tables():
        op.execute("""
            INSERT INTO testset
                (ts_sid, ts_prj_sid, ts_name, ts_desc, ts_level, ts_case_count, ts_source, ts_has_ui_case,
                 create_by, create_time, update_by, update_time, is_delete)
            SELECT set_id, project_id, set_name, set_desc, set_level, case_count, '3', 0,
                   create_by, create_time, create_by, update_time, is_delete
            FROM test_exec_set legacy
            WHERE NOT EXISTS (SELECT 1 FROM testset WHERE ts_sid = legacy.set_id)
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
            WHERE parent_menu.perms = 'autotest:case:list'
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
    op.execute(f"DELETE FROM sys_role_menu WHERE menu_id IN (SELECT menu_id FROM sys_menu WHERE perms IN ({perms}))")
    op.execute(f"DELETE FROM sys_menu WHERE perms IN ({perms})")
    existing = _existing_tables()
    for table_name in (
        'testrunapply',
        'testcaseinset',
        'testset',
        'testcase_file',
        'testcase_step_para',
        'testcase_step_info',
        'testcase',
        'testcase_tree',
    ):
        if table_name in existing:
            op.drop_table(table_name)
