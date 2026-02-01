import subprocess
from datetime import datetime


class TestExecutor:
    """测试执行器"""

    def __init__(self, db_manager):
        self.db = db_manager
        self.running = False
        self.current_plan = None

    def execute_case(self, case_info, environment=None):
        """执行单个测试用例"""
        start_time = datetime.now()
        result = {
            'case_id': case_info['case_id'],
            'start_time': start_time,
            'result': '未知',
            'duration': 0,
            'error': None
        }

        try:
            # 根据文件类型执行不同的命令
            file_path = case_info['file_path']

            if file_path.endswith('.py'):
                # Python测试用例
                cmd = f'python {file_path}'
                process = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=300
                )

                if process.returncode == 0:
                    result['result'] = '通过'
                else:
                    result['result'] = '失败'
                    result['error'] = process.stderr

            elif file_path.endswith('.robot'):
                # Robot Framework测试用例
                cmd = f'robot {file_path}'
                # 类似处理...

            result['duration'] = (datetime.now() - start_time).total_seconds()

        except subprocess.TimeoutExpired:
            result['result'] = '超时'
            result['duration'] = 300
        except Exception as e:
            result['result'] = '错误'
            result['error'] = str(e)

        # 更新数据库
        self._update_case_result(case_info['case_id'], result)

        return result

    def _update_case_result(self, case_id, result):
        """更新用例执行结果"""
        session = self.db.get_session()
        try:
            case = session.query(TestCase).filter_by(case_id=case_id).first()
            if case:
                case.status = result['result']
                case.last_executed = result['start_time']
                case.execution_duration = result['duration']
                case.execution_count += 1
                case.is_new = False

                if result['result'] == '通过':
                    case.success_count += 1
                    case.last_success_time = datetime.now()
                elif result['result'] == '失败':
                    case.failure_count += 1

                if result['error']:
                    case.error_message = result['error'][:1000]  # 限制长度

                # 保存执行记录
                execution = TestExecution(
                    case_id=case_id,
                    start_time=result['start_time'],
                    end_time=datetime.now(),
                    duration=result['duration'],
                    result=result['result']
                )
                session.add(execution)

                session.commit()
        finally:
            session.close()