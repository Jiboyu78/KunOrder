"""Keep persistent user files separate from bundled, read-only resources."""

import os
import sys
from pathlib import Path


def resource(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])) / name


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") if os.name == "nt" else os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else Path.home() / ".local" / "share") / "KunOrder"


def config_path() -> Path:
    return data_dir() / "config.json"


def legacy_paths():
    yield app_dir() / "config" / "config.json"
    if not getattr(sys, "frozen", False):
        yield app_dir() / "src" / "config" / "config.json"
