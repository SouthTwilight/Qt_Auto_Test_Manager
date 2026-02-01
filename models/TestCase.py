# models.py
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Float

# 导入 Base
from models.base import Base


class TestCase(Base):
    __tablename__ = 'test_cases'

    id = Column(Integer, primary_key=True)
    case_id = Column(String(100), unique=True, nullable=False)
    case_name = Column(String(200), nullable=False)
    file_path = Column(String(500), nullable=False)
    module = Column(String(200))
    description = Column(Text)

    # 执行状态
    status = Column(String(50), default='未执行')  # 未执行, 通过, 失败, 阻塞, 跳过
    last_executed = Column(DateTime)
    execution_duration = Column(Float, default=0.0)  # 执行时长（秒）
    execution_count = Column(Integer, default=0)

    # 新增标志
    is_new = Column(Boolean, default=True)
    created_time = Column(DateTime, default=datetime.now)
    modified_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 执行信息
    execution_info = Column(Text)
    error_message = Column(Text)
    screenshot_path = Column(String(500))

    # 优先级设置
    priority = Column(Integer, default=2)  # 1-紧急, 2-高, 3-中, 4-低
    tags = Column(String(200))

    # 执行策略相关
    last_success_time = Column(DateTime)
    failure_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)

    def to_dict(self):
        return {
            'id': self.id,
            'case_id': self.case_id,
            'case_name': self.case_name,
            'file_path': self.file_path,
            'status': self.status,
            'last_executed': self.last_executed.isoformat() if self.last_executed else None,
            'execution_duration': self.execution_duration,
            'is_new': self.is_new,
            'priority': self.priority,
            'failure_count': self.failure_count,
            'success_count': self.success_count
        }
