from datetime import datetime

from sqlalchemy import Column, DateTime, SmallInteger, String, Text, UniqueConstraint

from config.database import Base


class VariableTree(Base):
    __tablename__ = 'variable_tree'

    id = Column(String(50), primary_key=True)
    parent_id = Column(String(50), index=True)
    name = Column(String(500))
    project_id = Column(String(50), index=True)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    create_by = Column(String(50))
    update_by = Column(String(50))


class Variable(Base):
    __tablename__ = 'variable'
    __table_args__ = (UniqueConstraint('var_node', 'var_name', name='uk_variable_node_name'),)

    var_id = Column(String(64), primary_key=True)
    var_node = Column(String(64), index=True)
    var_name = Column(String(500), index=True)
    var_value = Column(Text)
    var_desc = Column(Text)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    create_by = Column(String(64))
    update_by = Column(String(64))
    is_delete = Column(SmallInteger, nullable=False, default=0, server_default='0')
    project_id = Column(String(64), index=True)
    var_type = Column(String(20), default='String', server_default='String')
