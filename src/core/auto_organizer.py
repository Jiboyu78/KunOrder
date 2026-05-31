import os
import shutil
import threading
from PyQt6.QtCore import QObject, pyqtSignal
from utils.logger import get_logger

# 尝试导入C++模块，如果失败则使用Python实现
try:
    from cpp.file_organizer_cpp import DirectoryMonitor
    CPP_AVAILABLE = True
except ImportError:
    CPP_AVAILABLE = False
    import time
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

class AutoMonitor(QObject):
    log_signal = pyqtSignal(str)

    def __init__(self, config_manager):
        super().__init__()
        self.config_manager = config_manager
        self.logger = get_logger(__name__)
        self.running = False
        self.monitor = None
        self.format_rules = self.config_manager.get("auto.format_rules")
        
        # 构建扩展名到分类的映射
        self.extension_map = {}
        for category, extensions in self.format_rules.items():
            for ext in extensions:
                self.extension_map[ext.lower()] = category

    def start(self):
        """启动自动监控"""
        if self.running:
            return
        
        self.running = True
        watch_folders = self.config_manager.get("auto.watch_folders")
        
        if CPP_AVAILABLE:
            self.log_signal.emit("使用C++目录监控")
            self.monitor = DirectoryMonitor()
            for folder in watch_folders:
                self.monitor.add_watch(folder)
            self.monitor.start(self.on_file_created)
        else:
            self.log_signal.emit("使用Python watchdog目录监控")
            self.event_handler = FileHandler(self)
            self.observer = Observer()
            for folder in watch_folders:
                self.observer.schedule(self.event_handler, folder, recursive=False)
            self.observer.start()

    def stop(self):
        """停止自动监控"""
        if not self.running:
            return
        
        self.running = False
        
        if CPP_AVAILABLE and self.monitor:
            self.monitor.stop()
        elif not CPP_AVAILABLE and self.observer:
            self.observer.stop()
            self.observer.join()
        
        self.log_signal.emit("自动监控已停止")

    def restart(self):
        """重启自动监控以应用新设置"""
        if self.running:
            self.stop()
        self.start()

    def is_running(self):
        return self.running

    def on_file_created(self, file_path):
        """当检测到新文件时调用"""
        # 确保是文件而不是文件夹
        if not os.path.isfile(file_path):
            return
        
        # 等待文件写入完成
        self.wait_for_file_ready(file_path)
        
        # 整理文件
        self.organize_file(file_path)

    def wait_for_file_ready(self, file_path, timeout=10):
        """等待文件写入完成"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                with open(file_path, 'rb'):
                    return
            except PermissionError:
                time.sleep(0.1)
        
        self.logger.warning(f"等待文件 {file_path} 超时")

    def organize_file(self, file_path):
        """按文件格式整理单个文件"""
        try:
            filename = os.path.basename(file_path)
            ext = os.path.splitext(filename)[1].lower()
            
            # 获取文件分类
            category = self.extension_map.get(ext, "其他文件")
            
            # 创建分类文件夹
            folder_path = os.path.dirname(file_path)
            category_folder = os.path.join(folder_path, category)
            os.makedirs(category_folder, exist_ok=True)
            
            # 移动文件
            target_path = os.path.join(category_folder, filename)
            
            # 处理重名文件
            counter = 1
            while os.path.exists(target_path):
                name, ext = os.path.splitext(filename)
                target_path = os.path.join(category_folder, f"{name}({counter}){ext}")
                counter += 1
            
            shutil.move(file_path, target_path)
            self.log_signal.emit(f"已整理文件: {filename} -> {category}")
            
        except Exception as e:
            self.logger.error(f"整理文件失败: {file_path}, 错误: {str(e)}")
            self.log_signal.emit(f"错误: 整理文件 {filename} 失败")

# Python fallback实现
if not CPP_AVAILABLE:
    class FileHandler(FileSystemEventHandler):
        def __init__(self, auto_monitor):
            self.auto_monitor = auto_monitor

        def on_created(self, event):
            if not event.is_directory:
                self.auto_monitor.on_file_created(event.src_path)

        def on_moved(self, event):
            if not event.is_directory:
                self.auto_monitor.on_file_created(event.dest_path)