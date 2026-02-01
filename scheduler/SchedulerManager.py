import time
from datetime import datetime, timedelta

import schedule

from models.TestCase import TestCase


class SchedulerManager:
    """定时任务管理器"""

    def __init__(self, executor, config=None):
        self.executor = executor
        self.config = config or {}
        self.is_running = False
        self.scheduled_jobs = []

    def schedule_daily_execution(self, start_hour=23, end_hour=8):
        """安排每日执行任务"""
        # 清理现有任务
        self.clear_schedule()

        # 添加每日检查任务（每分钟检查一次是否在执行时间窗口内）
        schedule.every().minute.do(self._check_and_execute, start_hour, end_hour)

        self.is_running = True

    def _check_and_execute(self, start_hour, end_hour):
        """检查并执行测试"""
        now = datetime.now()
        current_hour = now.hour

        # 检查是否在执行时间窗口内（晚上11点到次日8点）
        if not (current_hour >= start_hour or current_hour < end_hour):
            return

        # 检查是否有正在执行的计划
        if self.executor.running:
            print(f"{now}: 有测试计划正在执行，跳过本次定时任务")
            return

        # 执行测试计划
        self._execute_scheduled_tests()

    def _execute_scheduled_tests(self):
        """执行定时测试"""
        print(f"{datetime.now()}: 开始执行定时测试计划")

        # 获取需要执行的用例（按优先级排序）
        cases = self._get_cases_for_execution()

        if not cases:
            print("没有需要执行的测试用例")
            return

        # 执行测试
        self.executor.running = True
        try:
            for case in cases:
                result = self.executor.execute_case(case)
                print(f"执行用例 {case['case_name']}: {result['result']}")

                # 短暂暂停，避免资源占用过高
                time.sleep(0.5)
        finally:
            self.executor.running = False

    def _get_cases_for_execution(self):
        """获取需要执行的用例（按优先级排序）"""
        session = self.executor.db.get_session()
        try:
            # 1. 优先执行新增用例
            new_cases = session.query(TestCase).filter(
                TestCase.is_new == True
            ).all()

            # 2. 执行上次失败的用例
            failed_cases = session.query(TestCase).filter(
                TestCase.status.in_(['失败', '错误', '超时'])
            ).all()

            # 3. 长时间未执行的用例
            long_time_ago = datetime.now() - timedelta(days=7)
            old_cases = session.query(TestCase).filter(
                TestCase.last_executed < long_time_ago
            ).all()

            # 合并并去重
            all_cases = {}
            for case in new_cases + failed_cases + old_cases:
                if case.case_id not in all_cases:
                    all_cases[case.case_id] = case

            # 转换为字典列表
            return [case.to_dict() for case in all_cases.values()]

        finally:
            session.close()

    def clear_schedule(self):
        """清除所有定时任务"""
        schedule.clear()
        self.is_running = False