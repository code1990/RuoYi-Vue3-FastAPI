from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class TestTask(Base):
    __tablename__ = 'test_task'

    task_id = Column(String(50), primary_key=True)
    task_name = Column(String(500), nullable=False)
    task_status = Column(SmallInteger, nullable=False, default=1, server_default='1')
    task_type = Column(SmallInteger, nullable=False, default=1, server_default='1')
    task_desc = Column(Text)
    task_cron = Column(String(50))
    env_id = Column(String(50))
    agent_ids = Column(String(1000), nullable=False, default='')
    error_retry_count = Column(SmallInteger, nullable=False, default=0, server_default='0')
    single_exec_number = Column(SmallInteger, nullable=False, default=1, server_default='1')
    create_by = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    update_by = Column(String(50))
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    project_id = Column(String(50))
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')
    case_count = Column(Integer, nullable=False, default=0, server_default='0')
    task_source = Column(String(50), nullable=False, default='1', server_default='1')
    xxl_job_id = Column(Integer)
    schedule_status = Column(SmallInteger, nullable=False, default=0, server_default='0')
    fail_reason = Column(String(1000))


class TaskRunRecord(Base):
    __tablename__ = 'task_run_record'

    record_id = Column(String(50), primary_key=True)
    task_id = Column(String(50), nullable=False, index=True)
    project_id = Column(String(50), nullable=False)
    env_id = Column(String(50), nullable=False)
    error_retry_count = Column(SmallInteger, nullable=False, default=0)
    agent_ids = Column(String(1000), nullable=False, default='')
    single_exec_number = Column(SmallInteger, nullable=False, default=1)
    start_time = Column(DateTime)
    paused_time = Column(DateTime)
    recover_time = Column(DateTime)
    cost_time = Column(Integer)
    end_time = Column(DateTime)
    task_source = Column(SmallInteger, nullable=False, default=1)
    task_status = Column(SmallInteger, nullable=False, default=1)
    time_out = Column(Integer, nullable=False, default=3600, server_default='3600')
    create_time = Column(DateTime, default=datetime.now)
    create_by = Column(String(50))
    case_count = Column(Integer)
    run_type = Column(String(50))
    task_minio_name = Column(String(255))
    last_stat_time = Column(DateTime)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')
    overload_num = Column(Integer, nullable=False, default=0, server_default='0')
    fail_reason = Column(String(1000))


class TaskExecSetResult(Base):
    __tablename__ = 'task_exec_set_result'

    tsr_id = Column(String(50), primary_key=True)
    record_id = Column(String(50), nullable=False, index=True)
    sort = Column('sort', SmallInteger)
    time_out = Column(Integer, nullable=False, default=3600, server_default='3600')
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    status = Column(SmallInteger, nullable=False, default=1, server_default='1')
    case_num = Column(Integer)
    set_id = Column(String(50))
    task_id = Column(String(50))
    has_ui_case = Column(SmallInteger, nullable=False, default=0, server_default='0')
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TaskExecCaseResult(Base):
    __tablename__ = 'task_exec_case_result'

    id = Column(String(50), primary_key=True)
    task_id = Column(String(50), index=True)
    record_id = Column(String(50), index=True)
    set_id = Column(String(50), index=True)
    case_id = Column(String(50))
    start_time = Column(DateTime)
    paused_time = Column(DateTime)
    recover_time = Column(DateTime)
    end_time = Column(DateTime)
    cost_time = Column(Integer, nullable=False, default=0, server_default='0')
    result_status = Column(SmallInteger, nullable=False, default=4, server_default='4')
    result_message = Column(Text)
    result_minio_id = Column(Integer)
    agent_address = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    case_name = Column(String(500))
    time_out = Column(String(50), nullable=False, default='3600', server_default='3600')
    dispatch_time = Column(DateTime)
    agent_id = Column(String(50))
    last_stat_time = Column(DateTime)
    exec_num = Column(Integer, nullable=False, default=0, server_default='0')
    is_reload = Column(SmallInteger, nullable=False, default=0, server_default='0')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    overload_num = Column(Integer, nullable=False, default=0, server_default='0')
    step_type = Column(Integer, nullable=False, default=210901, server_default='210901')
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TaskExecStepResult(Base):
    __tablename__ = 'task_exec_step_result'

    id = Column(String(50), primary_key=True)
    task_id = Column(String(50))
    record_id = Column(String(50), index=True)
    set_id = Column(String(50))
    case_id = Column(String(50), index=True)
    step_id = Column(String(50), index=True)
    step_name = Column(String(200))
    start_time = Column(DateTime)
    paused_time = Column(DateTime)
    recover_time = Column(DateTime)
    end_time = Column(DateTime)
    cost_time = Column(Integer, nullable=False, default=0, server_default='0')
    result_status = Column(SmallInteger, nullable=False, default=4, server_default='4')
    result_message = Column(Text)
    agent_address = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    last_stat_time = Column(DateTime)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    step_sort = Column(Integer)
    action_sort = Column(Integer)
    screen_minio_id = Column(Integer)
    step_type = Column(Integer)
    fail_page_data = Column(Text)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TaskAlarm(Base):
    __tablename__ = 'task_alarm'

    id = Column(String(50), primary_key=True)
    record_id = Column(String(50), index=True)
    alarm_info = Column(Text)
    create_time = Column(DateTime, default=datetime.now)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TestExecSet(Base):
    __tablename__ = 'test_exec_set'

    set_id = Column(String(50), primary_key=True)
    set_name = Column(String(500), nullable=False)
    set_desc = Column(Text)
    set_level = Column(String(20))
    case_count = Column(Integer, nullable=False, default=0, server_default='0')
    create_by = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    project_id = Column(String(50), index=True)
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')


class TestTaskExecSet(Base):
    __tablename__ = 'test_task_exec_set'

    id = Column(String(50), primary_key=True)
    task_id = Column(String(50), nullable=False, index=True)
    set_id = Column(String(50), nullable=False)
    sort = Column('sort', Integer, nullable=False, default=1, server_default='1')
    create_time = Column(DateTime, default=datetime.now)
