# models.py (优化版 - MySQL适配)
from urllib.parse import quote_plus  # 用于编码密码中的特殊字符

import yaml
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 导入 Base
from models.base import Base

class DatabaseManager:
    """MySQL数据库管理器"""

    def __init__(self, config_path=None):
        """
        从配置文件初始化MySQL连接
        配置文件格式参考下方的 config.yaml
        """
        # 如果没有指定配置路径，自动查找
        if config_path is None:
            import os
            from pathlib import Path
            # 获取当前文件所在目录
            current_file = Path(__file__).resolve()
            # 项目根目录应该是当前文件的上两级
            project_root = current_file.parent.parent
            config_path = project_root / 'config' / 'database_config.yaml'

        # 加载配置文件
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        db_config = config['database']['mysql']

        # 1. 构建 不包含连接池参数 的基础连接字符串
        self.connection_string = (
            f"mysql+{db_config['driver']}://"
            f"{db_config['username']}:"
            f"{quote_plus(db_config['password'])}@"
            f"{db_config['host']}:"
            f"{db_config['port']}/"
            f"{db_config['database']}"
            f"?charset={db_config.get('charset', 'utf8mb4')}"
            # 注意：这里不再添加 &pool_recycle=... 等参数
        )

        # 2. 将连接池参数作为关键字参数直接传递给 create_engine
        engine_args = {
            'echo': config['database'].get('echo_sql', False),
            'pool_size': db_config.get('pool_size', 5),
            'max_overflow': db_config.get('max_overflow', 10),
            'pool_recycle': db_config.get('pool_recycle', 3600),  # 移到这里
            'pool_pre_ping': db_config.get('pool_pre_ping', True)
        }

        # 3. 创建引擎时展开参数
        self.engine = create_engine(self.connection_string, **engine_args)

        # 导入所有模型以确保它们被注册到 Base.metadata
        from models.TestCase import TestCase
        from models.TestPlan import TestPlan
        from models.TestExecution import TestExecution

        # 创建所有表（如果不存在）
        Base.metadata.create_all(self.engine)

        # 创建会话工厂
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self):
        """获取数据库会话"""
        return self.Session()

    def test_connection(self):
        """测试数据库连接是否正常"""
        try:
            session = self.get_session()
            session.execute(text("SELECT 1"))
            session.close()
            return True
        except Exception as e:
            return False

if __name__ == "__main__":
    db_manager = DatabaseManager()
    if db_manager.test_connection():
        print("系统可以正常启动！")