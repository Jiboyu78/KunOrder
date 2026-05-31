import sys
import os
import argparse
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

# 添加src目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
from core.config_manager import ConfigManager
from utils.logger import setup_logger

def main():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="Windows文件整理工具")
    parser.add_argument("--manual", help="手动整理指定文件夹", type=str)
    parser.add_argument("--minimized", help="启动时最小化到状态栏", action="store_true")
    args = parser.parse_args()

    # 设置日志
    setup_logger()

    # 初始化配置管理器
    config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "default_config.json")
    config_manager = ConfigManager(config_path)

    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("FileOrganizer")
    app.setApplicationVersion("1.0")
    
    # 设置应用图标(请确保有这个图标文件)
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui", "resources", "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # 创建主窗口
    window = MainWindow(config_manager)
    
    # 处理命令行参数
    if args.minimized or config_manager.get("general.start_minimized"):
        window.hide()
    else:
        window.show()

    if args.manual:
        window.start_manual_organize(args.manual)

    # 运行事件循环
    sys.exit(app.exec())

if __name__ == "__main__":
    main()