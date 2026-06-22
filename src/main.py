"""
KunOrder - Windows 文件整理工具
主入口文件
"""

import sys
import os
import argparse

# 添加 src 目录到 Python 路径，确保 PyInstaller 打包后也能正确导入
_base = os.path.dirname(os.path.abspath(__file__))
if _base not in sys.path:
    sys.path.insert(0, _base)

from gui.main_window import MainWindow
from core.config_manager import ConfigManager
from utils.logger import setup_logger
from utils.helpers import get_config_path


def main():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="KunOrder - Windows文件整理工具")
    parser.add_argument("--manual", help="手动整理指定文件夹", type=str)
    parser.add_argument("--minimized", help="启动时最小化到状态栏", action="store_true")
    args = parser.parse_args()

    # 设置日志
    setup_logger()

    # 初始化配置管理器
    config_path = get_config_path()
    config_manager = ConfigManager(config_path)

    # 创建主窗口
    window = MainWindow(config_manager)

    # 处理命令行参数
    if args.minimized or config_manager.get("general.start_minimized", False):
        window.withdraw()
    else:
        window.deiconify()

    if args.manual:
        window._start_manual_organize(args.manual)

    # 运行主循环
    window.mainloop()


if __name__ == "__main__":
    main()