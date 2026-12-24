import logging
import sys
from logging.handlers import RotatingFileHandler

from src.utils.helpers import data_dir


def setup_logger():
    handlers = []
    if sys.stderr:
        handlers.append(logging.StreamHandler())
    error = None
    try:
        directory = data_dir() / "logs"
        directory.mkdir(parents=True, exist_ok=True)
        handlers.append(
            RotatingFileHandler(
                directory / "kunorder.log", maxBytes=2_000_000, backupCount=4, encoding="utf-8"
            )
        )
    except OSError as exc:
        error = f"无法写入日志文件 · {exc}"
    logging.basicConfig(
        level=logging.INFO,
        handlers=handlers or [logging.NullHandler()],
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return error
