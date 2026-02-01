# models.py
from sqlalchemy import Column, Integer, String, DateTime, Text, Float

# 导入 Base
from models.base import Base


class TestExecution(Base):
    __tablename__ = 'test_executions'

    id = Column(Integer, primary_key=True)
    case_id = Column(String(100))
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration = Column(Float)
    result = Column(String(50))
    log_path = Column(String(500))
    environment = Column(String(100))
    executor = Column(String(100))
    remarks = Column(Text)
