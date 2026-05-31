import json
import os
from utils.logger import get_logger

class ConfigManager:
    def __init__(self, config_path):
        self.config_path = config_path
        self.logger = get_logger(__name__)
        self.config = {}
        self.load()

    def load(self):
        """加载配置文件"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                self.logger.info(f"配置文件加载成功: {self.config_path}")
            else:
                self.logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
                self.config = self.get_default_config()
                self.save()
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {str(e)}")
            self.config = self.get_default_config()

    def save(self):
        """保存配置文件"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            self.logger.info(f"配置文件保存成功: {self.config_path}")
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {str(e)}")

    def get(self, key, default=None):
        """获取配置项，支持点分隔的嵌套键"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value

    def set(self, key, value):
        """设置配置项，支持点分隔的嵌套键"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value

    def get_default_config(self):
        """获取默认配置"""
        return {
            "manual": {
                "date_format": "%Y-%m-%d",
                "keep_original": False,
                "exclude_extensions": [".tmp", ".log", ".ini", ".dll", ".exe"]
            },
            "auto": {
                "watch_folders": [],
                "format_rules": {
                    "图片文件": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"],
                    "文档文件": [".doc", ".docx", ".pdf", ".txt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"],
                    "视频文件": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
                    "音频文件": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma"],
                    "压缩文件": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
                    "可执行文件": [".exe", ".msi", ".bat", ".cmd"],
                    "其他文件": []
                },
                "monitor_interval": 0
            },
            "general": {
                "start_minimized": False,
                "log_level": "INFO",
                "auto_start": False
            }
        }