from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class TestCaseTree(Base):
    __tablename__ = 'testcase_tree'

    id = Column(String(50), primary_key=True)
    parent_id = Column(String(50), index=True)
    name = Column(String(500))
    project_id = Column(String(50), index=True)
    pkname = Column(String(200))
    atfsync = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    create_by = Column(String(50))
    update_by = Column(String(50))


class TestCase(Base):
    __tablename__ = 'testcase'

    tc_sid = Column(String(50), primary_key=True)
    tc_tree_node = Column(String(50), index=True)
    tc_path = Column(String(500))
    tc_path_txt = Column(String(1000))
    tc_sno = Column(String(100))
    tc_name = Column(String(500), nullable=False)
    tc_desc = Column(Text)
    tc_type = Column(SmallInteger, nullable=False, default=1, server_default='1')
    tc_status = Column(SmallInteger, nullable=False, default=1, server_default='1')
    tc_priority_type = Column(String(20))
    tc_transaction_type = Column(String(50))
    group_status = Column(String(50))
    exec_mark = Column(String(50))
    system_name = Column(String(200))
    is_function_change = Column(String(500))
    atf_case_sid = Column(String(100))
    mc_sid = Column(String(100))
    mc_no = Column(String(100))
    tc_tags = Column(String(500))
    step_count = Column(Integer, nullable=False, default=0, server_default='0')
    project_id = Column(String(50))
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_by = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    update_by = Column(String(50))
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class TestCaseStepInfo(Base):
    __tablename__ = 'testcase_step_info'

    id = Column(String(50), primary_key=True)
    tcs_case_sid = Column(String(50), nullable=False, index=True)
    tcs_ext_id = Column(String(100))
    tcs_name = Column(String(500))
    tcs_remark = Column(String(500))
    tcs_type = Column(Integer, nullable=False, default=1, server_default='1')
    tcs_sort = Column(Integer, nullable=False, default=1, server_default='1')
    tcs_sort_str = Column(String(20))
    tcs_is_enable = Column(SmallInteger, nullable=False, default=1, server_default='1')
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class TestCaseStepPara(Base):
    __tablename__ = 'testcase_step_para'

    tcs_sid = Column(String(50), primary_key=True)
    tcs_case_info_id = Column(String(50), nullable=False, index=True)
    tcs_para_name = Column(String(500))
    tcs_data_req = Column(Text)
    tcs_expectation = Column(Text)
    tcs_function_para_id = Column(String(100))
    tcs_io_type = Column(String(20))
    tcs_operator = Column(String(50))
    tcs_precision = Column(String(50))
    tcs_control_type = Column(String(50))
    tcs_sync = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_time = Column(DateTime, default=datetime.now)


class TestCaseFile(Base):
    __tablename__ = 'testcase_file'

    id = Column(String(50), primary_key=True)
    testcase_id = Column(String(50), nullable=False, index=True)
    file_id = Column(String(100))
    debug_type = Column(SmallInteger, nullable=False, default=1, server_default='1')
    create_time = Column(DateTime, default=datetime.now)


class TestSet(Base):
    __tablename__ = 'testset'

    ts_sid = Column(String(50), primary_key=True)
    ts_prj_sid = Column(String(50), index=True)
    ts_name = Column(String(500), nullable=False)
    ts_desc = Column(Text)
    ts_level = Column(String(20))
    ts_case_count = Column(Integer, nullable=False, default=0, server_default='0')
    ts_source = Column(String(20), nullable=False, default='1', server_default='1')
    ts_has_ui_case = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_by = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    update_by = Column(String(50))
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TestCaseInSet(Base):
    __tablename__ = 'testcaseinset'

    tcis_sid = Column(String(50), primary_key=True)
    tcis_set_sid = Column(String(50), nullable=False, index=True)
    tcis_exec_sid = Column(String(50))
    tcis_case_sid = Column(String(50), nullable=False, index=True)
    tcis_req_sid = Column(String(50))
    tcis_sort = Column(Integer, nullable=False, default=1, server_default='1')
    tcis_result_flag = Column(String(20))
    deleted = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_time = Column(DateTime, default=datetime.now)


class TestRunApply(Base):
    __tablename__ = 'testrunapply'

    sid = Column(String(50), primary_key=True)
    testrunno = Column(String(100))
    name = Column(String(500))
    status = Column(SmallInteger, nullable=False, default=1, server_default='1')
    starttime = Column(DateTime)
    endtime = Column(DateTime)
    cost_time = Column(Integer)
    scenariomum = Column(Integer)
    processnum = Column(Integer)
    testcasenum = Column(Integer)
    resourcedemand_minrunner = Column(Integer)
    resourcedemand_maxrunner = Column(Integer)
    lock_flag = Column(SmallInteger, nullable=False, default=0, server_default='0')
    tra_lock = Column(SmallInteger, nullable=False, default=0, server_default='0')
    tra_emailid = Column(String(100))
    tra_smsid = Column(String(100))
    agent = Column(String(1000))
    env_id = Column(String(50))
    project_id = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')
