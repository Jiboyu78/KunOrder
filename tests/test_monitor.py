import os
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.core.auto_organizer import AutoOrganizer, Watch
from src.core.config_manager import ConfigManager
from src.core.manual_organizer import ManualOrganizer


class MonitorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.folders = [self.root / name for name in ("工作", "下载")]
        for folder in self.folders:
            folder.mkdir()
        self.settings = ConfigManager()
        self.settings.save(
            {"auto.watch_folders": list(map(str, self.folders)), "auto.debounce_interval": 0.1}
        )
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.addCleanup(self.executor.shutdown)
        self.logs = []
        self.monitor = AutoOrganizer(
            self.settings, self.executor, lambda text, kind: self.logs.append((text, kind))
        )
        self.addCleanup(self.stop)

    def wait_for(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.025)
        self.fail(f"Timed out waiting for monitor. Log: {self.logs}")

    def stop(self):
        self.monitor.stop()
        if self.monitor._thread:
            self.monitor._thread.join(3)
            self.assertFalse(self.monitor._thread.is_alive())

    def test_stability_uses_last_write_and_ignores_excluded(self):
        folder = self.folders[0]
        watch = Watch(folder, ManualOrganizer(self.settings), 2.5)
        self.addCleanup(watch.signal.close)
        watch.signal.close()  # Deterministic polling with simulated monotonic time.
        now = watch.last_scan
        (folder / "partial.tmp").write_text("tmp")
        self.assertFalse(watch.ready(now + 1))
        file = folder / "file"
        file.write_text("first")
        self.assertFalse(watch.ready(now + 2))
        file.write_text("second block")
        self.assertFalse(watch.ready(now + 4))
        self.assertFalse(watch.ready(now + 6))
        self.assertTrue(watch.ready(now + 6.5))
        self.assertFalse(watch.ready(now + 10))

    def test_two_folders_new_names_and_no_self_trigger(self):
        old = self.folders[0] / "resume.part"
        old.write_text("test")
        self.monitor.start()
        self.wait_for(lambda: self.monitor.active == 2)
        old.rename(old.with_suffix(".txt"))
        for i in range(5):
            (self.folders[1] / f"file{i}").write_text("test")
        self.wait_for(lambda: len([x for x in self.logs if "整理结束" in x[0]]) >= 2)
        self.assertEqual(len(list(self.folders[1].glob("*/*"))), 5)
        self.assertEqual(len(list(self.folders[0].glob("*/resume.txt"))), 1)
        time.sleep(0.65)
        self.assertEqual(sum("检测到新文件" in x[0] for x in self.logs), 2)

    def test_stopped_generation_does_not_move_queued_work(self):
        gate = threading.Event()
        self.executor.submit(gate.wait, 8)
        self.addCleanup(gate.set)
        self.monitor.start()
        self.wait_for(lambda: self.monitor.active == 2)
        file = self.folders[0] / "data"
        file.write_text("original")
        time.sleep(1.1)
        self.stop()
        self.monitor.start()
        self.wait_for(lambda: self.monitor.active == 2)
        gate.set()
        self.executor.submit(lambda: None).result(3)
        self.assertTrue(file.exists())

    def test_missing_directory_does_not_claim_running(self):
        self.settings.save({"auto.watch_folders": [str(self.root / "missing")]})
        self.monitor.start()
        self.wait_for(lambda: not self.monitor.is_running())
        self.assertEqual(self.monitor.active, 0)
        self.assertTrue(any(kind == "error" for _, kind in self.logs))

    @unittest.skipUnless(os.name == "nt", "Windows notification API")
    def test_windows_signal_is_owned_and_released(self):
        watch = Watch(self.folders[0], ManualOrganizer(self.settings), 1)
        self.addCleanup(watch.signal.close)
        self.assertTrue(watch.signal.handle)
        (self.folders[0] / "notify").write_text("x")
        self.wait_for(watch.signal.changed)
        watch.signal.close()
        self.assertIsNone(watch.signal.handle)
