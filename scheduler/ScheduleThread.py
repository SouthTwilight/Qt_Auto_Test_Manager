import time

import schedule
from PyQt5.QtCore import *


class ScheduleThread(QThread):
    """定时任务检查线程"""

    def run(self):
        while True:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次