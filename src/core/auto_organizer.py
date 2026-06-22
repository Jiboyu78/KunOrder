"""
自动监控整理模块 - 按日期模式整理
使用 ctypes Win32 目录监控，零外部依赖
"""

import os
import time
import threading
from utils.logger import get_logger
from utils.win32_monitor import DirectoryMonitor


class AutoOrganizer:
    """自动监控整理器，监控指定文件夹，新文件到达时按日期整理"""

    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.logger = get_logger(__name__)
        self.running = False
        self.monitor = None
        self._log_callback = None
        self._debounce_timers = {}  # 防抖定时器：folder_path -> timer
        self._debounce_interval = 2.0  # 防抖间隔（秒）

    def set_log_callback(self, callback):
        """设置日志回调函数"""
        self._log_callback = callback

    def _log(self, message):
        """输出日志"""
        self.logger.info(message)
        if self._log_callback:
            self._log_callback(message)

    def start(self):
        """启动自动监控"""
        if self.running:
            return

        watch_folders = self.config_manager.get("auto.watch_folders", [])
        if not watch_folders:
            self._log("没有设置监控文件夹")
            return

        self.monitor = DirectoryMonitor()
        for folder in watch_folders:
            if os.path.isdir(folder):
                self.monitor.add_watch(folder)
                self._log(f"已添加监控: {folder}")
            else:
                self._log(f"警告: 文件夹不存在 {folder}")

        self.monitor.start(self._on_file_created)
        self.running = True
        self._log("自动监控已开启（日期模式）")

    def stop(self):
        """停止自动监控"""
        if not self.running:
            return

        self.running = False
        if self.monitor:
            self.monitor.stop()
            self.monitor = None

        # 取消所有防抖定时器
        for timer in self._debounce_timers.values():
            timer.cancel()
        self._debounce_timers.clear()

        self._log("自动监控已停止")

    def restart(self):
        """重启自动监控以应用新设置"""
        if self.running:
            self.stop()
        self.start()

    def is_running(self):
        """返回监控是否正在运行"""
        return self.running

    def _on_file_created(self, file_path):
        """当检测到新文件时调用"""
        # 确保是文件而不是文件夹
        if not os.path.isfile(file_path):
            return

        # 获取文件所在文件夹
        folder_path = os.path.dirname(file_path)

        # 防抖：如果在防抖间隔内已有待处理的整理请求，则取消上一个
        if folder_path in self._debounce_timers:
            self._debounce_timers[folder_path].cancel()

        # 等待防抖间隔后再执行整理
        timer = threading.Timer(self._debounce_interval, self._trigger_organize, args=(folder_path,))
        timer.daemon = True
        self._debounce_timers[folder_path] = timer
        timer.start()

    def _trigger_organize(self, folder_path):
        """触发对指定文件夹的日期整理"""
        if not self.running:
            return

        # 从防抖定时器中移除
        self._debounce_timers.pop(folder_path, None)

        self._log(f"检测到新文件，开始整理: {folder_path}")

        # 导入 ManualOrganizer 复用整理逻辑
        import sys
        import os
        _base = os.path.dirname(os.path.abspath(__file__))
        if _base not in sys.path:
            sys.path.insert(0, _base)
        from core.manual_organizer import ManualOrganizer

        organizer = ManualOrganizer(self.config_manager)
        try:
            organizer.organize(folder_path, self._log_callback)
        except Exception as e:
            self.logger.error(f"自动整理失败: {folder_path}, 错误: {str(e)}")
            self._log(f"错误: 自动整理失败 - {str(e)}")