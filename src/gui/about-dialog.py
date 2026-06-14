from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QWidget)
from PyQt6.QtCore import Qt

class AboutWidget(QWidget):
    """关于页面内容（用于嵌入标签页）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title_label = QLabel("<h1>文件整理工具</h1>")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        
        version_label = QLabel("<h3>版本: 1.0</h3>")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version_label)
        
        developer_label = QLabel("<h3>开发者: 你的姓名</h3>")
        developer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(developer_label)
        
        layout.addSpacing(20)
        
        description_label = QLabel(
            "一款轻量高效的Windows文件整理工具\n"
            "支持手动按日期递归整理和自动按格式监控整理"
        )
        description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(description_label)


class AboutDialog(QDialog):
    """关于对话框（独立弹出窗口）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于文件整理工具")
        self.setFixedSize(400, 320)
        
        layout = QVBoxLayout(self)
        
        # 嵌入内容
        about_widget = AboutWidget()
        layout.addWidget(about_widget)
        
        # 关闭按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)