from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
import os
import time
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class FileMonitorThread(QThread):
    """文件监控线程"""
    file_changed = pyqtSignal(str, str)  # event_type, file_path

    def __init__(self, root_path, parent=None):
        super().__init__(parent)
        self.root_path = root_path
        self.running = True

        class FileChangeHandler(FileSystemEventHandler):
            def __init__(self, callback):
                self.callback = callback

            def on_created(self, event):
                if not event.is_directory:
                    self.callback('创建', event.src_path)

            def on_modified(self, event):
                if not event.is_directory:
                    self.callback('修改', event.src_path)

        self.event_handler = FileChangeHandler(self.emit_file_changed)
        self.observer = Observer()

    def emit_file_changed(self, event_type, file_path):
        self.file_changed.emit(event_type, file_path)

    def run(self):
        self.observer.schedule(self.event_handler, str(self.root_path), recursive=True)
        self.observer.start()

        while self.running:
            time.sleep(1)

    def stop(self):
        self.running = False
        self.observer.stop()
        self.observer.join()
