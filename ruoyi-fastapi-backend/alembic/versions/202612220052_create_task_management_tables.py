"""create task management tables and menus

Revision ID: 202612220052
Revises: 202612220051
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220052'
down_revision = '202612220051'
branch_labels = None
depends_on = None

BUTTON_PERMS = [
    ('任务新增', 'autotest:task:add'),
    ('任务修改', 'autotest:task:edit'),
    ('任务删除', 'autotest:task:remove'),
    ('任务执行', 'autotest:task:execute'),
    ('任务重置', 'autotest:task:reset'),
]

EXEC_SETS = [
    ('set-batch', '2批量出入金_批量修改席位密码', '批量出入金及修改席位密码执行集', 'P1', 18),
    ('set-daily', '2每日系统检查项-初始化洗数', '每日系统检查项初始化洗数执行集', 'P1', 12),
]


def _existing_tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing_tables = _existing_tables()
    if 'test_task' not in existing_tables:
        op.create_table(
            'test_task',
            sa.Column('task_id', sa.String(50), primary_key=True),
            sa.Column('task_name', sa.String(500), nullable=False),
            sa.Column('task_status', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('task_type', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('task_desc', sa.Text()),
            sa.Column('task_cron', sa.String(50)),
            sa.Column('env_id', sa.String(50)),
            sa.Column('agent_ids', sa.String(1000), nullable=False, server_default=''),
            sa.Column('error_retry_count', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('single_exec_number', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('create_by', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_by', sa.String(50)),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('project_id', sa.String(50)),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('case_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('task_source', sa.String(50), nullable=False, server_default='1'),
            sa.Column('xxl_job_id', sa.Integer()),
            sa.Column('schedule_status', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('fail_reason', sa.String(1000)),
            comment='自动化测试任务',
        )
        op.create_index('idx_task_project_id', 'test_task', ['project_id'])
        op.create_index('idx_task_status', 'test_task', ['task_status'])
        op.create_index('idx_task_type', 'test_task', ['task_type'])
        op.create_index('idx_task_create_time', 'test_task', ['create_time'])

    if 'task_run_record' not in existing_tables:
        op.create_table(
            'task_run_record',
            sa.Column('record_id', sa.String(50), primary_key=True),
            sa.Column('task_id', sa.String(50), nullable=False),
            sa.Column('project_id', sa.String(50), nullable=False),
            sa.Column('env_id', sa.String(50), nullable=False),
            sa.Column('error_retry_count', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('agent_ids', sa.String(1000), nullable=False, server_default=''),
            sa.Column('single_exec_number', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('start_time', sa.DateTime()),
            sa.Column('paused_time', sa.DateTime()),
            sa.Column('recover_time', sa.DateTime()),
            sa.Column('cost_time', sa.Integer()),
            sa.Column('end_time', sa.DateTime()),
            sa.Column('task_source', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('task_status', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('time_out', sa.Integer(), nullable=False, server_default='3600'),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('create_by', sa.String(50)),
            sa.Column('case_count', sa.Integer()),
            sa.Column('run_type', sa.String(50)),
            sa.Column('task_minio_name', sa.String(255)),
            sa.Column('last_stat_time', sa.DateTime()),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('overload_num', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('fail_reason', sa.String(1000)),
            comment='任务执行历史记录',
        )
        op.create_index('idx_run_task_id', 'task_run_record', ['task_id'])
        op.create_index('idx_run_project_id', 'task_run_record', ['project_id'])
        op.create_index('idx_run_task_status', 'task_run_record', ['task_status'])
        op.create_index('idx_run_start_time', 'task_run_record', ['start_time'])

    if 'task_exec_set_result' not in existing_tables:
        op.create_table(
            'task_exec_set_result',
            sa.Column('tsr_id', sa.String(50), primary_key=True),
            sa.Column('record_id', sa.String(50), nullable=False),
            sa.Column('sort', sa.SmallInteger()),
            sa.Column('time_out', sa.Integer(), nullable=False, server_default='3600'),
            sa.Column('start_time', sa.DateTime()),
            sa.Column('end_time', sa.DateTime()),
            sa.Column('status', sa.SmallInteger(), nullable=False, server_default='1'),
            sa.Column('case_num', sa.Integer()),
            sa.Column('set_id', sa.String(50)),
            sa.Column('task_id', sa.String(50)),
            sa.Column('has_ui_case', sa.SmallInteger(), nullable=False, server_default='0'),
            comment='执行集执行结果',
        )
        op.create_index('idx_set_record_id', 'task_exec_set_result', ['record_id'])
        op.create_index('idx_set_record_status', 'task_exec_set_result', ['record_id', 'status'])

    if 'task_exec_case_result' not in existing_tables:
        op.create_table(
            'task_exec_case_result',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('task_id', sa.String(50)),
            sa.Column('record_id', sa.String(50)),
            sa.Column('set_id', sa.String(50)),
            sa.Column('case_id', sa.String(50)),
            sa.Column('start_time', sa.DateTime()),
            sa.Column('paused_time', sa.DateTime()),
            sa.Column('recover_time', sa.DateTime()),
            sa.Column('end_time', sa.DateTime()),
            sa.Column('cost_time', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('result_status', sa.SmallInteger(), nullable=False, server_default='4'),
            sa.Column('result_message', sa.Text()),
            sa.Column('result_minio_id', sa.BigInteger()),
            sa.Column('agent_address', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('case_name', sa.String(500)),
            sa.Column('time_out', sa.String(50), nullable=False, server_default='3600'),
            sa.Column('dispatch_time', sa.DateTime()),
            sa.Column('agent_id', sa.String(50)),
            sa.Column('last_stat_time', sa.DateTime()),
            sa.Column('exec_num', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('is_reload', sa.SmallInteger(), nullable=False, server_default='0'),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('overload_num', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('step_type', sa.Integer(), nullable=False, server_default='210901'),
            comment='用例执行结果表',
        )
        op.create_index('idx_case_record_id', 'task_exec_case_result', ['record_id'])
        op.create_index('idx_case_task_id', 'task_exec_case_result', ['task_id'])
        op.create_index('idx_case_set_id', 'task_exec_case_result', ['set_id'])
        op.create_index('idx_case_case_id', 'task_exec_case_result', ['case_id'])
        op.create_index('idx_case_result_status', 'task_exec_case_result', ['result_status'])

    if 'task_exec_step_result' not in existing_tables:
        op.create_table(
            'task_exec_step_result',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('task_id', sa.String(50)),
            sa.Column('record_id', sa.String(50)),
            sa.Column('set_id', sa.String(50)),
            sa.Column('case_id', sa.String(50)),
            sa.Column('step_id', sa.String(50)),
            sa.Column('step_name', sa.String(200)),
            sa.Column('start_time', sa.DateTime()),
            sa.Column('paused_time', sa.DateTime()),
            sa.Column('recover_time', sa.DateTime()),
            sa.Column('end_time', sa.DateTime()),
            sa.Column('cost_time', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('result_status', sa.SmallInteger(), nullable=False, server_default='4'),
            sa.Column('result_message', sa.Text()),
            sa.Column('agent_address', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('last_stat_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('step_sort', sa.Integer()),
            sa.Column('action_sort', sa.Integer()),
            sa.Column('screen_minio_id', sa.Integer()),
            sa.Column('step_type', sa.SmallInteger()),
            sa.Column('fail_page_data', sa.Text()),
            comment='测试任务用例步骤执行结果表',
        )
        op.create_index('idx_step_record_id', 'task_exec_step_result', ['record_id'])
        op.create_index('idx_step_case_id', 'task_exec_step_result', ['case_id'])
        op.create_index('idx_step_step_id', 'task_exec_step_result', ['step_id'])
        op.create_index('idx_step_result_status', 'task_exec_step_result', ['result_status'])

    if 'task_alarm' not in existing_tables:
        op.create_table(
            'task_alarm',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('record_id', sa.String(50)),
            sa.Column('alarm_info', sa.Text()),
            sa.Column('create_time', sa.DateTime()),
            comment='任务告警信息表',
        )
        op.create_index('idx_alarm_record_id', 'task_alarm', ['record_id'])

    if 'test_exec_set' not in existing_tables:
        op.create_table(
            'test_exec_set',
            sa.Column('set_id', sa.String(50), primary_key=True),
            sa.Column('set_name', sa.String(500), nullable=False),
            sa.Column('set_desc', sa.Text()),
            sa.Column('set_level', sa.String(20)),
            sa.Column('case_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('create_by', sa.String(50)),
            sa.Column('create_time', sa.DateTime()),
            sa.Column('update_time', sa.DateTime()),
            sa.Column('project_id', sa.String(50)),
            sa.Column('is_delete', sa.SmallInteger(), nullable=False, server_default='0'),
            comment='执行集扩展表',
        )
        op.create_index('idx_exec_set_project', 'test_exec_set', ['project_id'])

    if 'test_task_exec_set' not in existing_tables:
        op.create_table(
            'test_task_exec_set',
            sa.Column('id', sa.String(50), primary_key=True),
            sa.Column('task_id', sa.String(50), nullable=False),
            sa.Column('set_id', sa.String(50), nullable=False),
            sa.Column('sort', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('create_time', sa.DateTime()),
            comment='任务与执行集关联表',
        )
        op.create_index('idx_task_set_task', 'test_task_exec_set', ['task_id'])

    for set_id, set_name, set_desc, set_level, case_count in EXEC_SETS:
        op.execute(f"""
            INSERT INTO test_exec_set
                (set_id, set_name, set_desc, set_level, case_count, create_by, create_time, update_time, project_id, is_delete)
            SELECT '{set_id}', '{set_name}', '{set_desc}', '{set_level}', {case_count}, 'admin',
                   CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, '517', 0
            WHERE NOT EXISTS (SELECT 1 FROM test_exec_set WHERE set_id = '{set_id}')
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
            WHERE parent_menu.perms = 'autotest:task:list'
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
    for table_name in (
        'test_task_exec_set',
        'test_exec_set',
        'task_alarm',
        'task_exec_step_result',
        'task_exec_case_result',
        'task_exec_set_result',
        'task_run_record',
        'test_task',
    ):
        if table_name in existing_tables:
            op.drop_table(table_name)
