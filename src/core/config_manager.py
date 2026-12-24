"""Validate settings before applying them. Never replace a good file with a partial write."""

import json
import logging
import math
import os
import re
import tempfile
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from src.utils.helpers import resource

log = logging.getLogger(__name__)
DEFAULTS = json.loads(resource("config/default_config.json").read_text(encoding="utf-8"))
INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = re.compile(r"(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", re.I)


def date_folder(pattern, when):
    # Keep formatting portable between Windows' C runtime and POSIX strftime.
    if not pattern or "%" in re.sub(r"%[aAbBdjHmMSUwWyY%]", "", pattern):
        raise ValueError("日期格式无效，请使用 %Y-%m-%d 或 %Y年%m月 等格式")
    name = when.strftime(pattern)
    if (
        not name
        or len(name) > 120
        or name.endswith((" ", "."))
        or INVALID_NAME.search(name)
        or RESERVED.fullmatch(name)
    ):
        raise ValueError("日期格式必须生成单个有效的文件夹名，不能包含路径或保留名称")
    return name


def normalize_extensions(values):
    result = []
    for value in values:
        suffix = value.strip().lower().lstrip(".")
        if not suffix:
            continue
        if INVALID_NAME.search(suffix) or any(c in suffix for c in " ,，"):
            raise ValueError(f"扩展名无效 · {value}")
        if "." + suffix not in result:
            result.append("." + suffix)
    return result


def validate(candidate):
    if not isinstance(candidate, dict):
        raise ValueError("配置应为 JSON 对象")
    result = deepcopy(candidate)
    for section, defaults in DEFAULTS.items():
        part = result.setdefault(section, {})
        if not isinstance(part, dict):
            raise ValueError(f"{section} 配置无效")
        for key, default in defaults.items():
            value = part.setdefault(key, deepcopy(default))
            if isinstance(default, float):
                valid = type(value) in (int, float) and 0.1 <= value <= 3600 and math.isfinite(value)
                if not valid:
                    raise ValueError("监控等待时间须为 0.1 至 3600 秒")
            elif not isinstance(value, type(default)):
                raise ValueError(f"{section}.{key} 类型无效")
            if isinstance(value, list) and not all(isinstance(item, str) for item in value):
                raise ValueError(f"{section}.{key} 应为文本列表")
    manual = result["manual"]
    date_folder(manual["date_format"], datetime.now())
    manual["exclude_extensions"] = normalize_extensions(manual["exclude_extensions"])
    auto = result["auto"]
    folders = {}
    for folder in auto["watch_folders"]:
        if not os.path.isabs(folder) or "\x00" in folder:
            raise ValueError("监控目录必须使用绝对路径")
        folders[os.path.normcase(os.path.normpath(folder))] = os.path.normpath(folder)
    auto["watch_folders"] = list(folders.values())
    if not folders:
        auto["enabled"] = False
    if result["general"]["log_level"] not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        result["general"]["log_level"] = "INFO"
    return result


class ConfigManager:
    def __init__(self, config_path=None, legacy=()):
        self.path = Path(config_path) if config_path else None
        self.config = deepcopy(DEFAULTS)
        self.warning = None
        if self.path:
            self._load(legacy)

    def _load(self, legacy):
        try:
            source = next((p for p in (self.path, *legacy) if p.is_file()), None)
            if source:
                try:
                    self.config = validate(json.loads(source.read_text(encoding="utf-8-sig")))
                except (ValueError, OverflowError) as exc:
                    if source == self.path:
                        backup = source.with_suffix(datetime.now().strftime(".%Y%m%d%H%M%S%f.bak"))
                        source.rename(backup)
                    else:
                        backup = source
                    self.warning = f"配置无效，已使用默认值。旧文件保存在 {backup} · {exc}"
                    log.warning(self.warning)
            if source != self.path or self.warning:
                self.save()
        except OSError as exc:
            self.warning = f"无法读写配置 · {exc}"
            log.warning(self.warning)

    def get(self, key, default=None):
        value = self.config
        for field in key.split("."):
            if not isinstance(value, dict) or field not in value:
                return default
            value = value[field]
        return deepcopy(value)

    def save(self, changes=None):
        """changes is a mapping of dotted keys. Commit in memory only after os.replace."""
        candidate = deepcopy(self.config)
        for key, value in (changes or {}).items():
            section, field = key.split(".", 1)
            candidate[section][field] = value
        candidate = validate(candidate)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    "w", dir=self.path.parent, encoding="utf-8", delete=False
                ) as temp:
                    temp_path = Path(temp.name)
                    json.dump(candidate, temp, ensure_ascii=False, indent=2, allow_nan=False)
                    temp.flush()
                    os.fsync(temp.fileno())
                os.replace(temp_path, self.path)
            finally:
                if temp_path:
                    temp_path.unlink(missing_ok=True)
        self.config = candidate
