# main_window.py
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from executor.ExecutionThread import ExecutionThread
from executor.TestExecutor import TestExecutor
from models.DatabaseManager import DatabaseManager
from models.TestCase import TestCase
from models.TestPlan import TestPlan
from scanner.ScanThread import ScanThread
from scanner.TestCaseScanner import TestCaseScanner
from scheduler.ScheduleThread import ScheduleThread
from scheduler.SchedulerManager import SchedulerManager
from system.FileMonitorThread import FileMonitorThread


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.execution_thread = None
        self.schedule_thread = None
        self.file_monitor = None
        self.scheduler = None
        self.executor = None
        self.scanner = None
        self.db_manager = None
        self.interval_spin = None
        self.end_time_edit = None
        self.start_time_edit = None
        self.path_input = None
        self.plan_list = None
        self.new_label = None
        self.failed_label = None
        self.passed_label = None
        self.total_label = None
        self.execution_log = None
        self.case_table = None
        self.priority_filter = None
        self.status_filter = None
        self.search_input = None
        self.schedule_btn = None
        self.status_bar = None
        self.tab_widget = None
        self.init_ui()
        self.init_components()

    def init_ui(self, parent=None):
        self.setWindowTitle("自动化测试管理系统")
        self.setGeometry(100, 100, 1200, 800)

        # 设置窗口图标
        self.setWindowIcon(self._create_app_icon())

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        layout = QVBoxLayout(central_widget)

        # 工具栏
        self.create_toolbar()

        # 创建标签页
        self.tab_widget = QTabWidget(parent)
        layout.addWidget(self.tab_widget)

        # 添加各个标签页
        self.create_case_tab()
        self.create_execution_tab()
        self.create_plan_tab()
        self.create_settings_tab()

        # 状态栏
        self.status_bar = QStatusBar(parent)
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _create_app_icon(self):
        """创建应用程序图标"""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制背景圆形
        painter.setBrush(QBrush(QColor(52, 152, 219)))  # 蓝色
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 56, 56)

        # 绘制 "T" 字母表示 Test
        painter.setPen(QPen(Qt.white, 3))
        font = QFont("Arial", 28, QFont.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "T")

        painter.end()

        return QIcon(pixmap)

    def create_toolbar(self):
        toolbar = self.addToolBar("工具栏")
        toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)

        # 使用 Qt 内置标准图标
        style = self.style()

        # 扫描按钮
        scan_btn = QAction(style.standardIcon(QStyle.SP_BrowserReload), "扫描用例", self)
        scan_btn.triggered.connect(self.scan_cases)
        toolbar.addAction(scan_btn)

        toolbar.addSeparator()

        # 执行按钮
        run_btn = QAction(style.standardIcon(QStyle.SP_MediaPlay), "执行选中", self)
        run_btn.triggered.connect(self.execute_selected)
        toolbar.addAction(run_btn)

        # 停止按钮
        stop_btn = QAction(style.standardIcon(QStyle.SP_MediaStop), "停止执行", self)
        stop_btn.triggered.connect(self.stop_execution)
        toolbar.addAction(stop_btn)

        toolbar.addSeparator()

        # 定时任务控制
        self.schedule_btn = QAction(style.standardIcon(QStyle.SP_DialogApplyButton), "启动定时", self)
        self.schedule_btn.triggered.connect(self.toggle_schedule)
        toolbar.addAction(self.schedule_btn)

    def stop_execution(self):
        """优雅地停止所有正在执行的任务"""
        if not self._is_any_thread_running():
            QMessageBox.information(self, "提示", "当前没有正在执行的任务")
            return

        reply = QMessageBox.question(
            self,
            "确认停止",
            "确定要停止所有正在执行的任务吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self._stop_all_threads()
            self.status_bar.showMessage("正在停止所有任务...")

    def _is_any_thread_running(self):
        """检查是否有线程正在运行"""
        threads_to_check = ['scan_thread', 'execution_thread', 'file_monitor']
        for thread_name in threads_to_check:
            if hasattr(self, thread_name):
                thread = getattr(self, thread_name)
                if hasattr(thread, 'isRunning') and thread.isRunning():
                    return True
        return False

    def _stop_all_threads(self):
        """停止所有线程"""
        # 1. 停止扫描线程
        if hasattr(self, 'scan_thread') and self.scan_thread.isRunning():
            self.scan_thread.request_stop = True  # 设置停止标志
            self.scan_thread.wait(2000)  # 等待2秒

        # 2. 停止执行线程
        if hasattr(self, 'execution_thread') and self.execution_thread.isRunning():
            self.execution_thread.request_stop = True
            self.execution_thread.wait(2000)

        # 3. 停止文件监控
        if hasattr(self, 'file_monitor') and self.file_monitor.isRunning():
            self.file_monitor.running = False
            self.file_monitor.wait(2000)

        self.status_bar.showMessage("所有任务已停止")
        self.execution_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 用户停止了所有任务")

    def create_case_tab(self, parent=None):
        """创建用例管理标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 搜索和筛选栏
        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索用例...")
        filter_layout.addWidget(self.search_input)

        self.status_filter = QComboBox(parent)
        self.status_filter.addItems(["所有状态", "未执行", "通过", "失败", "新增"])
        filter_layout.addWidget(QLabel("状态:"))
        filter_layout.addWidget(self.status_filter)

        self.priority_filter = QComboBox(parent)
        self.priority_filter.addItems(["所有优先级", "紧急", "高", "中", "低"])
        filter_layout.addWidget(QLabel("优先级:"))
        filter_layout.addWidget(self.priority_filter)

        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # 用例表格
        self.case_table = QTableWidget(parent)
        self.case_table.setColumnCount(8)
        self.case_table.setHorizontalHeaderLabels([
            "选择", "用例ID", "用例名称", "状态", "最后执行", "执行时长",
            "优先级", "路径"
        ])
        self.case_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.case_table)

        # 操作按钮
        btn_layout = QHBoxLayout()
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.select_all_cases)
        btn_layout.addWidget(select_all_btn)

        invert_select_btn = QPushButton("反选")
        invert_select_btn.clicked.connect(self.invert_selection)
        btn_layout.addWidget(invert_select_btn)

        btn_layout.addStretch()

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.refresh_cases)
        btn_layout.addWidget(refresh_btn)

        layout.addLayout(btn_layout)

        self.tab_widget.addTab(tab, "用例管理")

    def select_all_cases(self):
        """全选表格中的所有用例"""
        row_count = self.case_table.rowCount()
        for row in range(row_count):
            # 获取每一行的复选框widget
            checkbox_widget = self.case_table.cellWidget(row, 0)
            if checkbox_widget:
                # 找到widget中的QCheckBox
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(True)
        # 更新状态栏
        self.status_bar.showMessage(f"已全选 {row_count} 个用例")

    def invert_selection(self):
        """反选表格中的所有用例"""
        row_count = self.case_table.rowCount()
        checked_count = 0
        unchecked_count = 0
        for row in range(row_count):
            checkbox_widget = self.case_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    # 反选状态
                    checkbox.setChecked(not checkbox.isChecked())
                    # 统计选中/未选中数量
                    if checkbox.isChecked():
                        checked_count += 1
                    else:
                        unchecked_count += 1
        # 更新状态栏
        self.status_bar.showMessage(f"反选完成: 已选 {checked_count} 个，未选 {unchecked_count} 个")

    def create_execution_tab(self):
        """创建执行结果标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 执行日志
        self.execution_log = QTextEdit()
        self.execution_log.setReadOnly(True)
        layout.addWidget(self.execution_log)

        # 统计信息
        stats_layout = QHBoxLayout()

        self.total_label = QLabel("总数: 0")
        stats_layout.addWidget(self.total_label)

        self.passed_label = QLabel("通过: 0")
        stats_layout.addWidget(self.passed_label)

        self.failed_label = QLabel("失败: 0")
        stats_layout.addWidget(self.failed_label)

        self.new_label = QLabel("新增: 0")
        stats_layout.addWidget(self.new_label)

        stats_layout.addStretch()
        layout.addLayout(stats_layout)

        self.tab_widget.addTab(tab, "执行结果")

    def create_plan_tab(self, parent=None):
        """创建测试计划标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 计划列表
        self.plan_list = QListWidget(parent)
        layout.addWidget(self.plan_list)

        # 计划操作按钮
        btn_layout = QHBoxLayout()

        add_plan_btn = QPushButton("添加计划")
        add_plan_btn.clicked.connect(self.add_test_plan)
        btn_layout.addWidget(add_plan_btn)

        edit_plan_btn = QPushButton("编辑计划")
        edit_plan_btn.clicked.connect(self.edit_test_plan)
        btn_layout.addWidget(edit_plan_btn)

        delete_plan_btn = QPushButton("删除计划")
        delete_plan_btn.clicked.connect(self.delete_test_plan)
        btn_layout.addWidget(delete_plan_btn)

        btn_layout.addStretch()

        execute_plan_btn = QPushButton("执行计划")
        execute_plan_btn.clicked.connect(self.execute_test_plan)
        btn_layout.addWidget(execute_plan_btn)

        layout.addLayout(btn_layout)

        self.tab_widget.addTab(tab, "测试计划")

    def create_settings_tab(self, parent=None):
        """创建设置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 路径设置
        path_group = QGroupBox("测试目录设置")
        path_layout = QVBoxLayout()

        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请输入测试用例根目录路径")
        path_layout.addWidget(self.path_input)

        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_directory)
        path_layout.addWidget(browse_btn)

        path_group.setLayout(path_layout)
        layout.addWidget(path_group)

        # 定时任务设置
        schedule_group = QGroupBox("定时任务设置")
        schedule_layout = QFormLayout(parent)

        self.start_time_edit = QTimeEdit()
        self.start_time_edit.setTime(QTime(23, 0))
        schedule_layout.addRow("开始时间:", self.start_time_edit)

        self.end_time_edit = QTimeEdit()
        self.end_time_edit.setTime(QTime(8, 0))
        schedule_layout.addRow("结束时间:", self.end_time_edit)

        self.interval_spin = QSpinBox(parent)
        self.interval_spin.setRange(1, 60)
        self.interval_spin.setValue(5)
        self.interval_spin.setSuffix(" 分钟")
        schedule_layout.addRow("检查间隔:", self.interval_spin)

        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)

        layout.addStretch()

        # 保存按钮
        save_btn = QPushButton("保存设置")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)

        self.tab_widget.addTab(tab, "系统设置")

    def init_components(self, parent=None):
        """初始化组件"""
        self.db_manager = DatabaseManager()
        self.scanner = TestCaseScanner(".")  # 默认当前目录
        self.executor = TestExecutor(self.db_manager)
        self.scheduler = SchedulerManager(self.executor)

        # 文件监控
        self.file_monitor = FileMonitorThread(self.scanner.root_path, self)
        self.file_monitor.file_changed.connect(self.on_file_changed)
        self.file_monitor.start()

        # 定时任务检查线程
        self.schedule_thread = ScheduleThread(parent)
        self.schedule_thread.start()

        # 加载测试计划
        self.load_test_plans()

    def scan_cases(self):
        """扫描测试用例"""
        self.status_bar.showMessage("正在扫描测试用例...")

        # 在后台线程中执行扫描
        scan_thread = ScanThread(self.scanner, self.db_manager)
        scan_thread.scan_completed.connect(self.on_scan_completed)
        scan_thread.start()

    def on_scan_completed(self, case_count):
        """扫描完成处理"""
        self.refresh_cases()
        self.status_bar.showMessage(f"扫描完成，发现 {case_count} 个测试用例")
        QMessageBox.information(self, "扫描完成", f"共发现 {case_count} 个测试用例")

    def refresh_cases(self):
        """刷新用例列表"""
        session = self.db_manager.get_session()
        try:
            cases = session.query(TestCase).all()

            self.case_table.setRowCount(len(cases))

            for row, case in enumerate(cases):
                # 选择框
                checkbox = QCheckBox()
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.addWidget(checkbox)
                checkbox_layout.setAlignment(Qt.AlignCenter)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                self.case_table.setCellWidget(row, 0, checkbox_widget)

                # 其他列
                self.case_table.setItem(row, 1, QTableWidgetItem(case.case_id))
                self.case_table.setItem(row, 2, QTableWidgetItem(case.case_name))

                status_item = QTableWidgetItem(case.status)
                # 根据状态设置颜色
                if case.status == '通过':
                    status_item.setForeground(QColor('green'))
                elif case.status == '失败':
                    status_item.setForeground(QColor('red'))
                elif case.status == '未执行':
                    status_item.setForeground(QColor('gray'))
                self.case_table.setItem(row, 3, status_item)

                last_executed = case.last_executed.strftime("%Y-%m-%d %H:%M") if case.last_executed else "从未"
                self.case_table.setItem(row, 4, QTableWidgetItem(last_executed))

                self.case_table.setItem(row, 5, QTableWidgetItem(f"{case.execution_duration:.2f}s"))

                priority_text = {1: "紧急", 2: "高", 3: "中", 4: "低"}.get(case.priority, "中")
                self.case_table.setItem(row, 6, QTableWidgetItem(priority_text))

                self.case_table.setItem(row, 7, QTableWidgetItem(case.file_path))

            self.case_table.resizeColumnsToContents()

            # 更新统计信息
            self.update_statistics()

        finally:
            session.close()

    def update_statistics(self):
        """更新统计信息"""
        session = self.db_manager.get_session()
        try:
            total = session.query(TestCase).count()
            passed = session.query(TestCase).filter(TestCase.status == '通过').count()
            failed = session.query(TestCase).filter(TestCase.status == '失败').count()
            new_cases = session.query(TestCase).filter(TestCase.is_new == True).count()

            self.total_label.setText(f"总数: {total}")
            self.passed_label.setText(f"通过: {passed}")
            self.failed_label.setText(f"失败: {failed}")
            self.new_label.setText(f"新增: {new_cases}")

        finally:
            session.close()

    def toggle_schedule(self):
        """切换定时任务状态"""
        style = self.style()
        if not self.scheduler.is_running:
            # 启动定时任务
            start_time = self.start_time_edit.time()
            end_time = self.end_time_edit.time()

            self.scheduler.schedule_daily_execution(
                start_hour=start_time.hour(),
                end_hour=end_time.hour()
            )

            self.schedule_btn.setIcon(style.standardIcon(QStyle.SP_DialogCancelButton))
            self.schedule_btn.setText("停止定时")
            self.status_bar.showMessage("定时任务已启动")
        else:
            # 停止定时任务
            self.scheduler.clear_schedule()
            self.schedule_btn.setIcon(style.standardIcon(QStyle.SP_DialogApplyButton))
            self.schedule_btn.setText("启动定时")
            self.status_bar.showMessage("定时任务已停止")

    def execute_selected(self):
        """执行选中的用例"""
        selected_cases = []

        for row in range(self.case_table.rowCount()):
            checkbox_widget = self.case_table.cellWidget(row, 0)
            checkbox = checkbox_widget.findChild(QCheckBox)

            if checkbox and checkbox.isChecked():
                case_id = self.case_table.item(row, 1).text()
                case_name = self.case_table.item(row, 2).text()
                selected_cases.append({
                    'case_id': case_id,
                    'case_name': case_name
                })

        if not selected_cases:
            QMessageBox.warning(self, "警告", "请先选择要执行的用例")
            return

        # 在后台线程中执行
        self.execution_thread = ExecutionThread(self.executor, selected_cases, self.db_manager)
        self.execution_thread.execution_progress.connect(self.on_execution_progress)
        self.execution_thread.execution_completed.connect(self.on_execution_completed)
        self.execution_thread.start()

        self.status_bar.showMessage(f"正在执行 {len(selected_cases)} 个用例...")

    def on_execution_progress(self, case_name, result):
        """执行进度更新"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {case_name}: {result}\n"
        self.execution_log.append(log_message)

    def on_execution_completed(self, total, passed, failed):
        """执行完成"""
        self.status_bar.showMessage(f"执行完成: 总数 {total}, 通过 {passed}, 失败 {failed}")
        self.refresh_cases()

        QMessageBox.information(
            self,
            "执行完成",
            f"执行完成！\n总数: {total}\n通过: {passed}\n失败: {failed}"
        )

    def on_file_changed(self, event_type, file_path):
        """文件变化处理"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] 文件{event_type}: {file_path}\n"
        self.execution_log.append(log_message)

        # 标记为新用例
        self.mark_as_new_case(file_path)

    def mark_as_new_case(self, file_path):
        """标记为新用例"""
        session = self.db_manager.get_session()
        try:
            case = session.query(TestCase).filter_by(file_path=file_path).first()
            if case:
                case.is_new = True
                case.modified_time = datetime.now()
                session.commit()
        finally:
            session.close()

    def browse_directory(self):
        """浏览目录"""
        directory = QFileDialog.getExistingDirectory(self, "选择测试用例目录")
        if directory:
            self.path_input.setText(directory)
            self.scanner.root_path = Path(directory)

    def save_settings(self):
        """保存设置"""
        # 这里可以保存配置到文件或数据库
        QMessageBox.information(self, "提示", "设置已保存")

    def load_test_plans(self):
        """加载测试计划列表"""
        self.plan_list.clear()
        session = self.db_manager.get_session()
        try:
            plans = session.query(TestPlan).all()
            for plan in plans:
                enabled_text = "✓" if plan.enabled else "✗"
                item_text = f"{enabled_text} {plan.plan_name} - {plan.schedule_type}"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, plan.id)  # 存储计划ID
                self.plan_list.addItem(item)
        finally:
            session.close()

    def add_test_plan(self):
        """添加测试计划"""
        dialog = TestPlanDialog(self, self.db_manager)
        if dialog.exec_() == QDialog.Accepted:
            self.load_test_plans()
            self.status_bar.showMessage("测试计划已添加")

    def edit_test_plan(self):
        """编辑测试计划"""
        current_item = self.plan_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择要编辑的计划")
            return

        plan_id = current_item.data(Qt.UserRole)
        session = self.db_manager.get_session()
        try:
            plan = session.query(TestPlan).filter_by(id=plan_id).first()
            if plan:
                dialog = TestPlanDialog(self, self.db_manager, plan)
                if dialog.exec_() == QDialog.Accepted:
                    self.load_test_plans()
                    self.status_bar.showMessage("测试计划已更新")
        finally:
            session.close()

    def delete_test_plan(self):
        """删除测试计划"""
        current_item = self.plan_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择要删除的计划")
            return

        reply = QMessageBox.question(
            self,
            "确认删除",
            "确定要删除该测试计划吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            plan_id = current_item.data(Qt.UserRole)
            session = self.db_manager.get_session()
            try:
                plan = session.query(TestPlan).filter_by(id=plan_id).first()
                if plan:
                    session.delete(plan)
                    session.commit()
                    self.load_test_plans()
                    self.status_bar.showMessage("测试计划已删除")
            finally:
                session.close()

    def execute_test_plan(self):
        """执行测试计划"""
        current_item = self.plan_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择要执行的计划")
            return

        plan_id = current_item.data(Qt.UserRole)
        session = self.db_manager.get_session()
        try:
            plan = session.query(TestPlan).filter_by(id=plan_id).first()
            if not plan:
                QMessageBox.warning(self, "警告", "测试计划不存在")
                return

            # 根据计划的包含路径获取用例
            import json
            included_paths = json.loads(plan.included_paths) if plan.included_paths else []
            excluded_paths = json.loads(plan.excluded_paths) if plan.excluded_paths else []

            # 查询符合条件的用例
            cases = session.query(TestCase).all()
            selected_cases = []

            for case in cases:
                # 检查是否在包含路径中
                if included_paths:
                    if not any(Path(case.file_path).is_relative_to(Path(path)) or path in case.file_path
                              for path in included_paths):
                        continue

                # 检查是否在排除路径中
                if excluded_paths:
                    if any(Path(case.file_path).is_relative_to(Path(path)) or path in case.file_path
                          for path in excluded_paths):
                        continue

                selected_cases.append({
                    'case_id': case.case_id,
                    'case_name': case.case_name
                })

            if not selected_cases:
                QMessageBox.information(self, "提示", "该计划下没有符合条件的测试用例")
                return

            # 更新最后执行时间
            plan.last_executed = datetime.now()
            session.commit()

            # 在后台线程中执行
            self.execution_thread = ExecutionThread(self.executor, selected_cases, self.db_manager)
            self.execution_thread.execution_progress.connect(self.on_execution_progress)
            self.execution_thread.execution_completed.connect(self.on_execution_completed)
            self.execution_thread.start()

            self.status_bar.showMessage(f"正在执行测试计划: {plan.plan_name} ({len(selected_cases)} 个用例)...")

        finally:
            session.close()

    def closeEvent(self, event):
        """关闭事件"""
        reply = QMessageBox.question(
            self,
            "确认退出",
            "确定要退出程序吗？程序会继续在后台运行定时任务。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # 隐藏到托盘而不是真正退出
            self.hide()
            self.tray_icon.showMessage(
                "自动化测试管理器",
                "程序已最小化到系统托盘",
                QSystemTrayIcon.Information,
                2000
            )
            event.ignore()
        else:
            event.ignore()


class TestPlanDialog(QDialog):
    """测试计划对话框"""

    def __init__(self, parent=None, db_manager=None, plan=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.plan = plan  # 如果是编辑模式，传入现有计划
        self.init_ui()

        # 如果是编辑模式，填充现有数据
        if self.plan:
            self.load_plan_data()

    def init_ui(self):
        """初始化UI"""
        title = "编辑测试计划" if self.plan else "添加测试计划"
        self.setWindowTitle(title)
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)

        # 计划名称
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("计划名称:"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("请输入计划名称")
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)

        # 描述
        desc_layout = QHBoxLayout()
        desc_layout.addWidget(QLabel("描述:"))
        self.desc_input = QTextEdit()
        self.desc_input.setMaximumHeight(80)
        self.desc_input.setPlaceholderText("请输入计划描述")
        desc_layout.addWidget(self.desc_input)
        layout.addLayout(desc_layout)

        # 调度类型
        schedule_layout = QHBoxLayout()
        schedule_layout.addWidget(QLabel("调度类型:"))
        self.schedule_type_combo = QComboBox()
        self.schedule_type_combo.addItems(["manual", "daily", "weekly", "custom"])
        schedule_layout.addWidget(self.schedule_type_combo)
        layout.addLayout(schedule_layout)

        # 调度时间
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("调度时间:"))
        self.schedule_time_input = QLineEdit()
        self.schedule_time_input.setPlaceholderText("如: 23:00 或 cron表达式")
        time_layout.addWidget(self.schedule_time_input)
        layout.addLayout(time_layout)

        # 包含路径
        include_layout = QHBoxLayout()
        include_layout.addWidget(QLabel("包含路径:"))
        self.include_paths_input = QTextEdit()
        self.include_paths_input.setMaximumHeight(60)
        self.include_paths_input.setPlaceholderText("每行一个路径，如:\ntests/unit\ntests/integration")
        include_layout.addWidget(self.include_paths_input)
        layout.addLayout(include_layout)

        # 排除路径
        exclude_layout = QHBoxLayout()
        exclude_layout.addWidget(QLabel("排除路径:"))
        self.exclude_paths_input = QTextEdit()
        self.exclude_paths_input.setMaximumHeight(60)
        self.exclude_paths_input.setPlaceholderText("每行一个路径")
        exclude_layout.addWidget(self.exclude_paths_input)
        layout.addLayout(exclude_layout)

        # 优先级顺序
        priority_layout = QHBoxLayout()
        priority_layout.addWidget(QLabel("优先级顺序:"))
        self.priority_input = QLineEdit()
        self.priority_input.setPlaceholderText("如: 1,2,3,4 (紧急,高,中,低)")
        priority_layout.addWidget(self.priority_input)
        layout.addLayout(priority_layout)

        # 是否启用
        self.enabled_checkbox = QCheckBox("启用此计划")
        self.enabled_checkbox.setChecked(True)
        layout.addWidget(self.enabled_checkbox)

        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_plan)
        button_layout.addWidget(save_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

    def load_plan_data(self):
        """加载计划数据到表单"""
        import json

        self.name_input.setText(self.plan.plan_name)
        self.desc_input.setText(self.plan.description or "")

        # 设置调度类型
        index = self.schedule_type_combo.findText(self.plan.schedule_type)
        if index >= 0:
            self.schedule_type_combo.setCurrentIndex(index)

        self.schedule_time_input.setText(self.plan.schedule_time or "")

        # 加载路径列表
        if self.plan.included_paths:
            try:
                paths = json.loads(self.plan.included_paths)
                self.include_paths_input.setText("\n".join(paths))
            except:
                self.include_paths_input.setText(self.plan.included_paths)

        if self.plan.excluded_paths:
            try:
                paths = json.loads(self.plan.excluded_paths)
                self.exclude_paths_input.setText("\n".join(paths))
            except:
                self.exclude_paths_input.setText(self.plan.excluded_paths)

        self.priority_input.setText(self.plan.priority_order or "")
        self.enabled_checkbox.setChecked(self.plan.enabled)

    def save_plan(self):
        """保存测试计划"""
        import json

        # 验证输入
        plan_name = self.name_input.text().strip()
        if not plan_name:
            QMessageBox.warning(self, "警告", "请输入计划名称")
            return

        # 处理路径列表
        include_paths = [p.strip() for p in self.include_paths_input.toPlainText().split('\n') if p.strip()]
        exclude_paths = [p.strip() for p in self.exclude_paths_input.toPlainText().split('\n') if p.strip()]

        session = self.db_manager.get_session()
        try:
            if self.plan:
                # 编辑模式：更新现有计划
                plan = session.query(TestPlan).filter_by(id=self.plan.id).first()
            else:
                # 添加模式：创建新计划
                plan = TestPlan()

            plan.plan_name = plan_name
            plan.description = self.desc_input.toPlainText().strip()
            plan.schedule_type = self.schedule_type_combo.currentText()
            plan.schedule_time = self.schedule_time_input.text().strip()
            plan.included_paths = json.dumps(include_paths, ensure_ascii=False)
            plan.excluded_paths = json.dumps(exclude_paths, ensure_ascii=False)
            plan.priority_order = self.priority_input.text().strip()
            plan.enabled = self.enabled_checkbox.isChecked()

            if not self.plan:
                session.add(plan)

            session.commit()
            self.accept()

        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")
            session.rollback()
        finally:
            session.close()










