"""
自动监控整理模块 - 按文件格式整理
使用 ctypes Win32 目录监控，零外部依赖
"""

import os
import shutil
import time
from utils.logger import get_logger
from utils.win32_monitor import DirectoryMonitor


class AutoOrganizer:
    """自动监控整理器，监控指定文件夹并按格式整理新文件"""

    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.logger = get_logger(__name__)
        self.running = False
        self.monitor = None
        self.format_rules = self.config_manager.get("auto.format_rules", {})
        self._log_callback = None

        # 构建扩展名到分类的映射
        self.extension_map = {}
        for category, extensions in self.format_rules.items():
            for ext in extensions:
                self.extension_map[ext.lower()] = category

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

        # 刷新配置
        self.format_rules = self.config_manager.get("auto.format_rules", {})
        self.extension_map = {}
        for category, extensions in self.format_rules.items():
            for ext in extensions:
                self.extension_map[ext.lower()] = category

        self.monitor = DirectoryMonitor()
        for folder in watch_folders:
            if os.path.isdir(folder):
                self.monitor.add_watch(folder)
                self._log(f"已添加监控: {folder}")
            else:
                self._log(f"警告: 文件夹不存在 {folder}")

        self.monitor.start(self._on_file_created)
        self.running = True
        self._log("自动监控已开启 (Win32 ReadDirectoryChangesW)")

    def stop(self):
        """停止自动监控"""
        if not self.running:
            return

        self.running = False
        if self.monitor:
            self.monitor.stop()
            self.monitor = None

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

        # 等待文件写入完成
        self._wait_for_file_ready(file_path)

        # 整理文件
        self._organize_file(file_path)

    def _wait_for_file_ready(self, file_path, timeout=10):
        """等待文件写入完成"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                # 尝试以独占方式打开文件
                with open(file_path, 'rb'):
                    return
            except (PermissionError, OSError):
                time.sleep(0.1)

        self.logger.warning(f"等待文件 {file_path} 超时")

    def _organize_file(self, file_path):
        """按文件格式整理单个文件"""
        try:
            filename = os.path.basename(file_path)
            ext = os.path.splitext(filename)[1].lower()

            # 获取文件分类
            category = self.extension_map.get(ext, "其他文件")

            # 创建分类文件夹
            folder_path = os.path.dirname(file_path)
            category_folder = os.path.join(folder_path, category)

            # 避免将文件夹移入自身
            if os.path.abspath(file_path).startswith(os.path.abspath(category_folder) + os.sep):
                return
            if not os.path.exists(category_folder):
                os.makedirs(category_folder, exist_ok=True)

            # 移动文件
            target_path = os.path.join(category_folder, filename)

            # 处理重名文件
            counter = 1
            while os.path.exists(target_path):
                name, ext_part = os.path.splitext(filename)
                target_path = os.path.join(category_folder, f"{name}({counter}){ext_part}")
                counter += 1

            shutil.move(file_path, target_path)
            self._log(f"已整理: {filename} -> {category}")

        except Exception as e:
            self.logger.error(f"整理文件失败: {file_path}, 错误: {str(e)}")
            self._log(f"错误: 整理文件 {os.path.basename(file_path)} 失败")