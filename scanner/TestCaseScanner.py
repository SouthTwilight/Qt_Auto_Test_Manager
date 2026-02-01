# manager.py
import hashlib
from datetime import datetime
from pathlib import Path


class TestCaseScanner:
    """测试用例扫描器"""

    def __init__(self, root_path):
        self.root_path = Path(root_path)
        self.case_patterns = ['*.py', '*.robot', '*.xml']  # 支持的文件类型

    def scan_test_cases(self):
        """扫描所有测试用例"""
        test_cases = []

        for pattern in self.case_patterns:
            for file_path in self.root_path.rglob(pattern):
                if self._is_test_file(file_path):
                    case_info = self._parse_test_case(file_path)
                    if case_info:
                        test_cases.append(case_info)

        return test_cases

    def _is_test_file(self, file_path):
        """判断是否为测试文件"""
        filename = file_path.name.lower()
        # 根据文件名特征判断
        if ('test' in filename or 'spec' in filename or
                'case' in filename or file_path.suffix in ['.py', '.robot']):
            return True
        return False

    def _parse_test_case(self, file_path):
        """解析测试用例文件"""
        try:
            # 生成唯一ID（基于文件路径的MD5）
            relative_path = file_path.relative_to(self.root_path)
            case_id = hashlib.md5(str(relative_path).encode()).hexdigest()[:16]

            return {
                'case_id': case_id,
                'case_name': file_path.stem,
                'file_path': str(file_path),
                'module': str(relative_path.parent),
                'created_time': datetime.fromtimestamp(file_path.stat().st_ctime),
                'modified_time': datetime.fromtimestamp(file_path.stat().st_mtime)
            }
        except Exception as e:
            print(f"解析文件失败 {file_path}: {e}")
            return None



