from datetime import datetime

from sqlalchemy import Column, Date, DateTime, SmallInteger, String

from config.database import Base


class TestProject(Base):
    __tablename__ = 'testproject'

    p_sid = Column(String(50), primary_key=True)
    p_name = Column(String(200), nullable=False)
    p_sno = Column(String(100), index=True)
    p_tree_sid = Column(String(50))
    p_type = Column(String(20), index=True)
    p_mode = Column(String(20))
    p_manager = Column(String(500))
    p_org = Column(String(200))
    p_aim = Column(String(500))
    p_desc = Column(String(500))
    p_status = Column(String(20), index=True, default='1', server_default='1')
    p_start_time = Column(Date)
    p_end_time = Column(Date)
    p_dev_name = Column(String(200))
    p_dev_sno = Column(String(100))
    p_dev_info = Column(String(500))
    p_del = Column(SmallInteger, nullable=False, default=0, server_default='0')
    create_by = Column(String(50))
    create_time = Column(DateTime, default=datetime.now)
    update_by = Column(String(50))
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
