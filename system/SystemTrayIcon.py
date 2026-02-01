from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
import os
from datetime import datetime


class SystemTrayIcon(QSystemTrayIcon):
    """系统托盘图标"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent

        # 创建托盘图标 - 使用标准图标或生成一个简单图标
        self.setIcon(self._create_app_icon())
        self.setToolTip("自动化测试管理器")

        # 创建右键菜单
        self.menu = QMenu()

        # 获取标准图标样式
        style = QApplication.style()

        self.show_action = QAction(style.standardIcon(QStyle.SP_ComputerIcon), "显示主界面", self)
        self.show_action.triggered.connect(self.parent.show)

        self.schedule_action = QAction(style.standardIcon(QStyle.SP_MessageBoxInformation), "定时任务状态", self)
        self.schedule_action.triggered.connect(self.show_schedule_status)

        self.scan_action = QAction(style.standardIcon(QStyle.SP_BrowserReload), "扫描用例", self)
        self.scan_action.triggered.connect(self.parent.scan_cases)

        self.exit_action = QAction(style.standardIcon(QStyle.SP_DialogCloseButton), "退出", self)
        self.exit_action.triggered.connect(self.exit_app)

        self.menu.addAction(self.show_action)
        self.menu.addAction(self.schedule_action)
        self.menu.addSeparator()
        self.menu.addAction(self.scan_action)
        self.menu.addSeparator()
        self.menu.addAction(self.exit_action)

        self.setContextMenu(self.menu)

        # 双击显示主界面
        self.activated.connect(self.on_tray_activated)

    def _create_app_icon(self):
        """创建一个简单的应用程序图标"""
        # 创建一个 64x64 的图标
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

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.parent.show()
            self.parent.activateWindow()

    def show_schedule_status(self):
        status = "运行中" if self.parent.scheduler.is_running else "已停止"
        self.showMessage("定时任务状态", f"定时任务: {status}", QSystemTrayIcon.Information, 2000)

    def exit_app(self):
        """完全退出应用程序"""
        reply = QMessageBox.question(
            self.parent,
            "确认退出",
            "确定要完全退出程序吗？\n定时任务将停止运行。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            # 停止所有线程
            if hasattr(self.parent, 'file_monitor') and self.parent.file_monitor:
                self.parent.file_monitor.stop()
            if hasattr(self.parent, 'schedule_thread') and self.parent.schedule_thread:
                self.parent.schedule_thread.quit()
            QApplication.quit()
