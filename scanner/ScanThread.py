from PyQt5.QtCore import *

from models.TestCase import TestCase


class ScanThread(QThread):
    """扫描线程"""
    scan_completed = pyqtSignal([int], name='scanCompleted')

    def __init__(self, scanner, db_manager, parent=None):
        super().__init__(parent)
        self.scanner = scanner
        self.db_manager = db_manager

    def run(self):
        cases = self.scanner.scan_test_cases()

        session = self.db_manager.get_session()
        try:
            # 更新数据库
            existing_ids = {case.case_id for case in session.query(TestCase.case_id).all()}

            for case_info in cases:
                if case_info['case_id'] not in existing_ids:
                    # 新增用例
                    test_case = TestCase(
                        case_id=case_info['case_id'],
                        case_name=case_info['case_name'],
                        file_path=case_info['file_path'],
                        module=case_info['module'],
                        is_new=True,
                        status='未执行'
                    )
                    session.add(test_case)

            session.commit()
            self.scan_completed.emit(len(cases))

        finally:
            session.close()