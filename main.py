import sys
import os
from PyQt5.QtWidgets import QApplication

from system.MainWindow import MainWindow
from system.SystemTrayIcon import SystemTrayIcon


def main():
    app = QApplication(sys.argv)

    # 设置应用程序信息
    app.setApplicationName("自动化测试管理系统")
    app.setOrganizationName("TestAuto")

    # 创建主窗口
    main_window = MainWindow()
    main_window.show()

    # 创建系统托盘
    tray_icon = SystemTrayIcon(main_window)
    tray_icon.show()
    main_window.tray_icon = tray_icon

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()