# models.py
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean

# 导入 Base
from models.base import Base


class TestPlan(Base):
    __tablename__ = 'test_plans'

    id = Column(Integer, primary_key=True)
    plan_name = Column(String(200), nullable=False)
    description = Column(Text)
    schedule_type = Column(String(50))  # daily, weekly, manual, custom
    schedule_time = Column(String(100))  # cron表达式或具体时间
    included_paths = Column(Text)  # JSON格式的路径列表
    excluded_paths = Column(Text)
    priority_order = Column(Text)  # 执行优先级规则
    enabled = Column(Boolean, default=True)
    created_time = Column(DateTime, default=datetime.now)
    last_executed = Column(DateTime)
