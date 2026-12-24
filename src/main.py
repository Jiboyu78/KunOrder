"""Windows GUI entry point. Also supports running python src/main.py from source."""

import argparse
import logging
import os
import sys
from pathlib import Path

if not __package__ and not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import VERSION
from src.core.config_manager import ConfigManager
from src.gui.main_window import MainWindow
from src.utils.helpers import config_path, legacy_paths
from src.utils.logger import setup_logger


def main():
    parser = argparse.ArgumentParser(description="KunOrder 文件整理工具")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--manual", metavar="目录", help="立即整理指定文件夹")
    mode.add_argument("--preview", metavar="目录", help="预览并确认后整理")
    parser.add_argument("--minimized", action="store_true", help="启动时最小化")
    parser.add_argument("--version", action="version", version=f"KunOrder {VERSION}")
    args = parser.parse_args()

    existing = False
    warning = setup_logger()
    if os.name == "nt":
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
        try:
            from src.utils.tray_icon import show_existing

            existing = show_existing()
        except Exception:
            logging.exception("Unable to check running instance")
        if existing and not (args.manual or args.preview):
            return

    config = ConfigManager(config_path(), legacy_paths())
    logging.getLogger().setLevel(config.get("general.log_level"))
    app = MainWindow(config)
    if warning:
        app.report(warning, "error")
    app.start(
        args.minimized or config.get("general.start_minimized"),
        args.manual,
        args.preview,
        auto=not existing,
    )
    app.mainloop()


if __name__ == "__main__":
    main()
