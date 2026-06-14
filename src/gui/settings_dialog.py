from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QWidget, QListWidget, QPushButton, QLineEdit, 
                             QFileDialog, QFormLayout, QCheckBox, QGroupBox,
                             QListWidgetItem)
from PyQt6.QtCore import Qt

from gui.about_dialog import AboutWidget

class SettingsDialog(QDialog):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("设置")
        self.setModal(True)
        self.resize(500, 400)
        
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 标签页
        self.tab_widget = QTabWidget()
        
        # 手动整理设置
        self.manual_tab = QWidget()
        self.init_manual_tab()
        self.tab_widget.addTab(self.manual_tab, "手动整理")
        
        # 自动整理设置
        self.auto_tab = QWidget()
        self.init_auto_tab()
        self.tab_widget.addTab(self.auto_tab, "自动整理")
        
        # 通用设置
        self.general_tab = QWidget()
        self.init_general_tab()
        self.tab_widget.addTab(self.general_tab, "通用")
        
        # 关于
        self.about_tab = AboutWidget()
        self.tab_widget.addTab(self.about_tab, "关于")
        
        layout.addWidget(self.tab_widget)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)

    def init_manual_tab(self):
        layout = QFormLayout(self.manual_tab)
        
        self.date_format_edit = QLineEdit()
        layout.addRow("日期格式:", self.date_format_edit)
        
        self.keep_original_check = QCheckBox("保留原文件(复制而非移动)")
        layout.addRow(self.keep_original_check)
        
        self.exclude_extensions_edit = QLineEdit()
        self.exclude_extensions_edit.setPlaceholderText("例如: .tmp, .log, .exe")
        layout.addRow("排除文件类型:", self.exclude_extensions_edit)

    def init_auto_tab(self):
        layout = QVBoxLayout(self.auto_tab)
        
        # 监控文件夹列表
        folder_group = QGroupBox("监控文件夹")
        folder_layout = QVBoxLayout(folder_group)
        
        self.folder_list = QListWidget()
        folder_layout.addWidget(self.folder_list)
        
        folder_btn_layout = QHBoxLayout()
        self.add_folder_btn = QPushButton("添加")
        self.add_folder_btn.clicked.connect(self.add_watch_folder)
        self.remove_folder_btn = QPushButton("删除")
        self.remove_folder_btn.clicked.connect(self.remove_watch_folder)
        folder_btn_layout.addWidget(self.add_folder_btn)
        folder_btn_layout.addWidget(self.remove_folder_btn)
        folder_layout.addLayout(folder_btn_layout)
        
        layout.addWidget(folder_group)

    def init_general_tab(self):
        layout = QVBoxLayout(self.general_tab)
        
        self.start_minimized_check = QCheckBox("启动时最小化到状态栏")
        layout.addWidget(self.start_minimized_check)
        
        self.auto_start_check = QCheckBox("开机自动启动")
        layout.addWidget(self.auto_start_check)

    def load_settings(self):
        # 手动整理设置
        self.date_format_edit.setText(self.config_manager.get("manual.date_format"))
        self.keep_original_check.setChecked(self.config_manager.get("manual.keep_original"))
        exclude_extensions = self.config_manager.get("manual.exclude_extensions")
        self.exclude_extensions_edit.setText(", ".join(exclude_extensions))
        
        # 自动整理设置
        watch_folders = self.config_manager.get("auto.watch_folders")
        self.folder_list.clear()
        for folder in watch_folders:
            item = QListWidgetItem(folder)
            item.setData(Qt.ItemDataRole.UserRole, folder)
            self.folder_list.addItem(item)
        
        # 通用设置
        self.start_minimized_check.setChecked(self.config_manager.get("general.start_minimized"))
        self.auto_start_check.setChecked(self.config_manager.get("general.auto_start"))

    def save_settings(self):
        # 手动整理设置
        self.config_manager.set("manual.date_format", self.date_format_edit.text())
        self.config_manager.set("manual.keep_original", self.keep_original_check.isChecked())
        
        exclude_text = self.exclude_extensions_edit.text()
        exclude_extensions = [ext.strip() for ext in exclude_text.split(",") if ext.strip()]
        self.config_manager.set("manual.exclude_extensions", exclude_extensions)
        
        # 自动整理设置
        watch_folders = []
        for i in range(self.folder_list.count()):
            watch_folders.append(self.folder_list.item(i).data(Qt.ItemDataRole.UserRole))
        self.config_manager.set("auto.watch_folders", watch_folders)
        
        # 通用设置
        self.config_manager.set("general.start_minimized", self.start_minimized_check.isChecked())
        self.config_manager.set("general.auto_start", self.auto_start_check.isChecked())
        
        # 保存配置文件
        self.config_manager.save()

    def add_watch_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "选择要监控的文件夹")
        if folder_path:
            # 检查是否已经添加
            for i in range(self.folder_list.count()):
                if self.folder_list.item(i).data(Qt.ItemDataRole.UserRole) == folder_path:
                    return
            
            item = QListWidgetItem(folder_path)
            item.setData(Qt.ItemDataRole.UserRole, folder_path)
            self.folder_list.addItem(item)

    def remove_watch_folder(self):
        current_item = self.folder_list.currentItem()
        if current_item:
            row = self.folder_list.row(current_item)
            self.folder_list.takeItem(row)

    def accept(self):
        self.save_settings()
        super().accept()