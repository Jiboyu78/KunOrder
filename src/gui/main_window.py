import os
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QTextEdit, QFileDialog, QSystemTrayIcon, 
                             QMenu, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QTextCursor

from core.manual_organizer import ManualOrganizer
from core.auto_monitor import AutoMonitor
from gui.settings_dialog import SettingsDialog
from gui.about_dialog import AboutDialog
from utils.logger import get_logger

class OrganizeThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool)

    def __init__(self, organizer, folder_path):
        super().__init__()
        self.organizer = organizer
        self.folder_path = folder_path

    def run(self):
        try:
            self.organizer.organize(self.folder_path, self.log_signal.emit)
            self.finished_signal.emit(True)
        except Exception as e:
            self.log_signal.emit(f"错误: {str(e)}")
            self.finished_signal.emit(False)

class MainWindow(QMainWindow):
    def __init__(self, config_manager):
        super().__init__()
        self.config_manager = config_manager
        self.logger = get_logger(__name__)
        self.auto_monitor = None
        self.tray_icon = None
        
        self.init_ui()
        self.init_tray()
        self.init_auto_monitor()

    def init_ui(self):
        self.setWindowTitle("文件整理工具 v1.0")
        self.setGeometry(100, 100, 600, 400)

        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 按钮区域
        button_layout = QHBoxLayout()

        self.manual_btn = QPushButton("手动递归整理(日期模式)")
        self.manual_btn.clicked.connect(self.on_manual_organize)
        button_layout.addWidget(self.manual_btn)

        self.auto_btn = QPushButton("开启自动监控整理")
        self.auto_btn.setCheckable(True)
        self.auto_btn.clicked.connect(self.on_auto_toggle)
        button_layout.addWidget(self.auto_btn)

        self.minimize_btn = QPushButton("最小化到状态栏")
        self.minimize_btn.clicked.connect(self.minimize_to_tray)
        button_layout.addWidget(self.minimize_btn)

        self.settings_btn = QPushButton("设置")
        self.settings_btn.clicked.connect(self.open_settings)
        button_layout.addWidget(self.settings_btn)

        layout.addLayout(button_layout)

        # 日志区域
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

    def init_tray(self):
        # 创建系统托盘图标
        self.tray_icon = QSystemTrayIcon(self)
        
        # 设置图标(请确保有这个图标文件)
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "icon.ico")
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            self.tray_icon.setIcon(self.windowIcon())

        # 创建托盘菜单
        tray_menu = QMenu()
        
        show_action = tray_menu.addAction("显示主窗口")
        show_action.triggered.connect(self.show)
        
        tray_menu.addSeparator()
        
        exit_action = tray_menu.addAction("退出")
        exit_action.triggered.connect(self.close_application)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def init_auto_monitor(self):
        try:
            self.auto_monitor = AutoMonitor(self.config_manager)
            self.auto_monitor.log_signal.connect(self.append_log)
        except Exception as e:
            self.logger.error(f"初始化自动监控失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"初始化自动监控失败: {str(e)}")

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show()

    def minimize_to_tray(self):
        self.hide()
        self.tray_icon.showMessage(
            "文件整理工具",
            "已最小化到状态栏",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )

    def close_application(self):
        if self.auto_monitor and self.auto_monitor.is_running():
            self.auto_monitor.stop()
        
        self.tray_icon.hide()
        QApplication.instance().quit()

    def closeEvent(self, event):
        event.ignore()
        self.minimize_to_tray()

    def append_log(self, message):
        self.log_text.append(message)
        # 自动滚动到底部
        self.log_text.moveCursor(QTextCursor.MoveOperation.End)

    def on_manual_organize(self):
        folder_path = QFileDialog.getExistingDirectory(self, "选择要整理的文件夹")
        if folder_path:
            self.start_manual_organize(folder_path)

    def start_manual_organize(self, folder_path):
        self.manual_btn.setEnabled(False)
        self.append_log(f"开始整理文件夹: {folder_path}")
        
        organizer = ManualOrganizer(self.config_manager)
        self.organize_thread = OrganizeThread(organizer, folder_path)
        self.organize_thread.log_signal.connect(self.append_log)
        self.organize_thread.finished_signal.connect(self.on_manual_finished)
        self.organize_thread.start()

    def on_manual_finished(self, success):
        self.manual_btn.setEnabled(True)
        if success:
            self.append_log("手动整理完成!")
        else:
            self.append_log("手动整理失败!")

    def on_auto_toggle(self, checked):
        if checked:
            watch_folders = self.config_manager.get("auto.watch_folders")
            if not watch_folders:
                QMessageBox.warning(self, "警告", "请先在设置中添加要监控的文件夹!")
                self.auto_btn.setChecked(False)
                return
            
            self.auto_monitor.start()
            self.auto_btn.setText("关闭自动监控整理")
            self.append_log("自动监控已开启")
        else:
            self.auto_monitor.stop()
            self.auto_btn.setText("开启自动监控整理")
            self.append_log("自动监控已关闭")

    def open_settings(self):
        dialog = SettingsDialog(self.config_manager, self)
        if dialog.exec():
            # 如果自动监控正在运行，重启它以应用新设置
            if self.auto_monitor and self.auto_monitor.is_running():
                self.auto_monitor.restart()
                self.append_log("自动监控已重启以应用新设置")

    def open_about(self):
        dialog = AboutDialog(self)
        dialog.exec()