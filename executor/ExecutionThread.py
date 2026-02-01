from PyQt5.QtCore import *

from models import TestCase


class ExecutionThread(QThread):
    """执行线程"""
    execution_progress = pyqtSignal(str, str)
    execution_completed = pyqtSignal(int, int, int)

    def __init__(self, executor, cases, db_manager):
        super().__init__()
        self.executor = executor
        self.cases = cases
        self.db_manager = db_manager

    def run(self):
        total = len(self.cases)
        passed = 0
        failed = 0

        session = self.db_manager.get_session()

        for case_info in self.cases:
            # 从数据库获取完整信息
            case = session.query(TestCase).filter_by(case_id=case_info['case_id']).first()
            if case:
                result = self.executor.execute_case(case.to_dict())
                self.execution_progress.emit(case.case_name, result['result'])

                if result['result'] == '通过':
                    passed += 1
                else:
                    failed += 1

        session.close()
        self.execution_completed.emit(total, passed, failed)