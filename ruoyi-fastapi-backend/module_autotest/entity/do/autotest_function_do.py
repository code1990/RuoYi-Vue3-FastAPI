from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text, UniqueConstraint

from config.database import Base


class CustomFunction(Base):
    __tablename__ = 'custom_function'

    id = Column(String(100), primary_key=True)
    cus_name = Column(String(200), index=True)
    cus_name_zh = Column(String(500))
    cus_node = Column(String(50), index=True)
    cus_type = Column(Integer)
    cus_desc = Column(Text)
    cus_is_step = Column(String(50))
    cus_language_type = Column(Integer)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    create_by = Column(String(50))
    update_by = Column(String(50))
    cus_code_block = Column(Text)
    cus_stage = Column(String(50))
    cus_is_sync = Column(Integer, default=0)
    cus_project_id = Column(String(50), index=True)
    is_delete = Column(Integer, default=0, index=True)
    atf_func_id = Column(String(100))
    is_step_function = Column(Integer, default=0)
    func_type = Column(String(100))
    old_func_id = Column('OLD_FUNC_ID', String(100))
    system_name = Column(String(200))


class CustomFunctionTree(Base):
    __tablename__ = 'custom_function_tree'

    id = Column(String(50), primary_key=True)
    parent_id = Column(String(50), index=True)
    name = Column(String(500))
    project_id = Column(String(50), index=True)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    create_by = Column(String(50))
    update_by = Column(String(50))
    pkname = Column(String(200))
    atsync = Column(Integer, nullable=False, default=0)


class CustomFunctionParam(Base):
    __tablename__ = 'custom_function_param'

    cus_in_para_sid = Column(String(100), primary_key=True)
    cus_fun_sid = Column(String(100), nullable=False, index=True)
    cus_para_name = Column(String(500))
    cus_para_type = Column(String(100))
    cus_para_sort = Column(Integer)
    cus_para_io_type = Column(String(100))
    cus_para_desc = Column(String(50))
    cus_para_name_zh = Column(String(500))
    cus_para_length = Column(String(50))
    cus_para_enum = Column(String(500))
    cus_para_default_value = Column('cus_para_default_value', String(4500))
    cus_para_required = Column(Integer)
    cus_control_type = Column(String(50))
    old_cus_para_id = Column('OLD_CUS_PARA_ID', String(100))


class CustomFunctionInputPara(Base):
    __tablename__ = 'customfunction_input_para'

    cus_in_para_sid = Column(String(100), primary_key=True)
    cus_fun_sid = Column(String(100), nullable=False, index=True)
    cus_para_name = Column(String(500))
    cus_para_type = Column(String(100))
    cus_para_sort = Column(Integer)
    cus_para_io_type = Column(String(100))
    cus_para_desc = Column(String(50))
    cus_para_name_zh = Column(String(500))
    cus_para_length = Column(String(50))
    cus_para_enum = Column(String(500))
    cus_para_default_value = Column('cus_para_default_value', String(4500))
    cus_para_required = Column(Integer)
    cus_control_type = Column(String(50))
    old_cus_para_id = Column('OLD_CUS_PARA_ID', String(100))


class CustomFunctionTag(Base):
    __tablename__ = 'custom_function_tag'
    __table_args__ = (UniqueConstraint('function_id', 'tag_name', name='uk_custom_function_tag'),)

    id = Column(String(100), primary_key=True)
    function_id = Column(String(100), nullable=False, index=True)
    tag_name = Column(String(100), nullable=False)
    create_time = Column(DateTime, default=datetime.now)
    create_by = Column(String(50))
