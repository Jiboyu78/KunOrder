"""
工具函数模块
"""

import os
import sys


def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容 PyInstaller 打包"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 打包后的临时目录
        base_path = sys._MEIPASS
    else:
        # 开发环境
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    return os.path.join(base_path, relative_path)


def get_app_dir():
    """获取应用程序所在目录"""
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    # PyInstaller 单文件模式时，可执行文件目录
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    # 开发环境
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_config_path():
    """获取配置文件路径"""
    # 配置文件放在可执行文件同级目录下的 config 文件夹
    app_dir = get_app_dir()
    config_dir = os.path.join(app_dir, "config")
    os.makedirs(config_dir, exist_ok=True)
    return os.path.join(config_dir, "config.json")