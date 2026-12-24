import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from src.core.config_manager import ConfigManager, date_folder
from src.utils.helpers import config_path, resource


class ConfigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "配置" / "config.json"

    def test_legacy_migration_and_defaults(self):
        old = self.path.parents[1] / "legacy.json"
        old.write_text('{"manual":{"keep_original":true},"future":2}')
        cfg = ConfigManager(self.path, [old])
        self.assertTrue(cfg.get("manual.keep_original"))
        self.assertTrue(cfg.get("general.close_to_tray"))
        self.assertFalse(cfg.get("auto.enabled"))
        self.assertEqual(ConfigManager(self.path).get("future"), 2)
        self.assertTrue(old.exists())

    def test_corrupt_file_backed_up(self):
        self.path.parent.mkdir()
        self.path.write_bytes(b"\x00\xff")
        with self.assertLogs(level="WARNING"):
            cfg = ConfigManager(self.path)
        self.assertTrue(cfg.warning)
        self.assertEqual(next(self.path.parent.glob("*.bak")).read_bytes(), b"\x00\xff")
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), cfg.config)

    def test_bad_input_cannot_change_memory_or_disk(self):
        cfg = ConfigManager(self.path)
        before = self.path.read_bytes()
        for key, value in (
            ("auto.debounce_interval", float("nan")),
            ("auto.debounce_interval", -1),
            ("auto.watch_folders", ["relative/path"]),
            ("general.auto_start", "false"),
            ("manual.exclude_extensions", [3]),
            ("manual.date_format", "../elsewhere"),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                cfg.save({key: value})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(cfg.get("auto.debounce_interval"), 2)

    def test_no_invalid_date_directory(self):
        for name in ("NUL", ".", "..", "C:", "a ", "%Q", "a/b", "a\\b", ">", "AUX.pdf", "%"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                date_folder(name, datetime.now())
        self.assertEqual(date_folder("%Y年%m月", datetime(2020, 1, 2)), "2020年01月")

    def test_replace_failure_preserves_previous_config(self):
        cfg = ConfigManager(self.path)
        before = self.path.read_bytes()
        with patch("os.replace", side_effect=OSError("disk full")), self.assertRaises(OSError):
            cfg.save({"general.close_to_tray": False})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue(cfg.get("general.close_to_tray"))
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_resource_and_user_storage_are_separate(self):
        with patch("sys._MEIPASS", str(self.path.parent), create=True):
            self.assertEqual(resource("test"), self.path.parent / "test")
            self.assertNotIn(self.path.parent, config_path().parents)

    def test_normalize_and_reload(self):
        config = ConfigManager(self.path)
        config.save(
            {
                "manual.exclude_extensions": [" LOG ", ".log", ".It", ""],
                "auto.watch_folders": [str(self.path.parent)] * 2,
                "auto.enabled": True,
            }
        )
        config = ConfigManager(self.path)
        self.assertEqual(config.get("manual.exclude_extensions"), [".log", ".it"])
        self.assertEqual(len(config.get("auto.watch_folders")), 1)
        self.assertTrue(config.get("auto.enabled"))
