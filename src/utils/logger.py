"""
日志模块
"""

import logging
import os
from datetime import datetime
from utils.helpers import get_app_dir


def setup_logger(level=logging.INFO):
    """设置全局日志配置"""
    log_dir = os.path.join(get_app_dir(), "logs")
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"kunorder_{datetime.now().strftime('%Y%m%d')}.log")

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def get_logger(name):
    """获取指定名称的日志记录器"""
    return logging.getLogger(name)