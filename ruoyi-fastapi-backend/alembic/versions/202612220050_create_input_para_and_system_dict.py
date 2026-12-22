"""create customfunction_input_para table and seed system name dictionary

Revision ID: 202612220050
Revises: 202612220049
"""

import sqlalchemy as sa
from alembic import op

revision = '202612220050'
down_revision = '202612220049'
branch_labels = None
depends_on = None

SYSTEM_NAME_DICTS = [
    ('核心业务系统', 'core', 1),
    ('交易系统', 'trade', 2),
    ('公共平台', 'platform', 3),
    ('行情系统', 'market', 4),
]


def upgrade() -> None:
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    if 'customfunction_input_para' not in existing_tables:
        op.create_table(
            'customfunction_input_para',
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
            comment='自定义函数入参出参配置表',
        )
        op.create_index('idx_input_para_fun_sid', 'customfunction_input_para', ['cus_fun_sid'])
        op.create_index('idx_input_para_sort', 'customfunction_input_para', ['cus_fun_sid', 'cus_para_io_type', 'cus_para_sort'])

    if 'custom_function_param' in existing_tables:
        op.execute("""
            INSERT INTO customfunction_input_para
                (cus_in_para_sid, cus_fun_sid, cus_para_name, cus_para_type, cus_para_sort,
                 cus_para_io_type, cus_para_desc, cus_para_name_zh, cus_para_length, cus_para_enum,
                 cus_para_default_value, cus_para_required, cus_control_type, OLD_CUS_PARA_ID)
            SELECT p.cus_in_para_sid, p.cus_fun_sid, p.cus_para_name, p.cus_para_type, p.cus_para_sort,
                   p.cus_para_io_type, p.cus_para_desc, p.cus_para_name_zh, p.cus_para_length, p.cus_para_enum,
                   p.cus_para_default_value, p.cus_para_required, p.cus_control_type, p.OLD_CUS_PARA_ID
            FROM custom_function_param p
            WHERE NOT EXISTS (
                SELECT 1 FROM customfunction_input_para target
                WHERE target.cus_in_para_sid = p.cus_in_para_sid
            )
        """)

    op.execute("""
        INSERT INTO sys_dict_type
            (dict_name, dict_type, status, create_by, create_time, update_by, update_time, remark)
        SELECT '自动化测试系统名称', 'autotest_system_name', '0', 'admin', CURRENT_TIMESTAMP,
               'admin', CURRENT_TIMESTAMP, '自动化测试函数系统名称'
        WHERE NOT EXISTS (SELECT 1 FROM sys_dict_type WHERE dict_type = 'autotest_system_name')
    """)
    for label, value, sort_no in SYSTEM_NAME_DICTS:
        op.execute(f"""
            INSERT INTO sys_dict_data
                (dict_sort, dict_label, dict_value, dict_type, css_class, list_class,
                 is_default, status, create_by, create_time, update_by, update_time, remark)
            SELECT {sort_no}, '{label}', '{value}', 'autotest_system_name', '', 'default',
                   'N', '0', 'admin', CURRENT_TIMESTAMP, 'admin', CURRENT_TIMESTAMP, '系统名称选项'
            WHERE NOT EXISTS (
                SELECT 1 FROM sys_dict_data
                WHERE dict_type = 'autotest_system_name' AND dict_value = '{value}'
            )
        """)


def downgrade() -> None:
    op.execute("""
        DELETE FROM sys_dict_data WHERE dict_type = 'autotest_system_name'
    """)
    op.execute("""
        DELETE FROM sys_dict_type WHERE dict_type = 'autotest_system_name'
    """)
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    if 'customfunction_input_para' in existing_tables:
        op.drop_table('customfunction_input_para')
