"""Detect stable new top-level files. All transfers share the manual job executor."""

import logging
import os
import stat
import threading
import time
from contextlib import ExitStack

from src.core.manual_organizer import ManualOrganizer, checked_root, is_link
from src.utils.win32_monitor import DirectorySignal

log = logging.getLogger(__name__)


class Watch:
    """All state for one folder belongs to the monitor thread."""

    def __init__(self, folder, organizer, interval):
        self.root = checked_root(folder)
        self.organizer = organizer
        self.interval = interval
        self.signal = DirectorySignal(self.root)
        self.pending = set()
        self.due = None
        self.job = None
        self.last_scan = time.monotonic()
        try:
            self.files = self._snapshot()
        except BaseException:
            self.signal.close()
            raise

    def _snapshot(self):
        snapshot = {}
        with os.scandir(self.root) as entries:
            for entry in entries:
                if not self.organizer.accepts(entry.name):
                    continue
                try:
                    info = entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if stat.S_ISREG(info.st_mode) and not is_link(info):
                    snapshot[entry.name] = (info.st_size, info.st_mtime_ns)
        return snapshot

    def ready(self, now):
        # A full periodic check also catches missed events on remote drives.
        timeout = 30 if self.signal.handle else 0.5
        if not (
            self.signal.changed()
            or now - self.last_scan >= timeout
            or (self.due is not None and now >= self.due)
        ):
            return False
        current = self._snapshot()
        self.last_scan = now
        self.pending.intersection_update(current)
        self.pending.update(current.keys() - self.files.keys())
        if not self.pending:
            self.due = None
        elif any(current[name] != self.files.get(name) for name in self.pending):
            self.due = now + self.interval
        self.files = current
        if self.due is None or now < self.due or (self.job and not self.job.done()):
            return False
        self.pending.clear()
        self.due = None
        return True


class AutoOrganizer:
    def __init__(self, config, executor, report):
        self.config = config
        self.executor = executor
        self.report = report
        self._stop = threading.Event()
        self._thread = None
        self.active = 0

    def start(self):
        folders = self.config.get("auto.watch_folders")
        if not folders or self.is_running():
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._monitor,
            args=(
                self._stop,
                folders,
                ManualOrganizer(self.config),
                self.config.get("auto.debounce_interval"),
            ),
            name="KunOrder-monitor",
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        # A slow network path must never freeze the window. The old generation owns
        # its handles and its cancellation token, even if start() follows immediately.
        self._stop.set()
        self.active = 0

    def is_running(self):
        return bool(self._thread and self._thread.is_alive() and not self._stop.is_set())

    def _monitor(self, stop, folders, organizer, interval):
        watches = []
        try:
            with ExitStack() as stack:
                for folder in folders:
                    if stop.is_set():
                        return
                    try:
                        watch = Watch(folder, organizer, interval)
                        stack.callback(watch.signal.close)
                        watches.append(watch)
                    except (OSError, ValueError) as exc:
                        self.report(f"无法监控 {folder} · {exc}", "error")
                if watches and not stop.is_set():
                    self.report(f"开始监控 {len(watches)} 个文件夹，等待时间 {interval:g} 秒", "auto")
                while watches and not stop.is_set():
                    if self._stop is stop:
                        self.active = len(watches)
                    for watch in list(watches):
                        try:
                            if watch.ready(time.monotonic()) and not stop.is_set():
                                watch.job = self.executor.submit(self._organize, watch, stop)
                        except (OSError, ValueError) as exc:
                            self.report(f"已停止监控 {watch.root} · {exc}", "error")
                            watch.signal.close()
                            watches.remove(watch)
                    stop.wait(min(0.25, interval))
        except Exception as exc:
            if not stop.is_set():
                log.exception("monitor")
                self.report(f"监控中断 · {exc}", "error")
        finally:
            if self._stop is stop:
                self.active = 0

    def _organize(self, watch, stop):
        if stop.is_set():
            return
        self.report(f"检测到新文件 · {watch.root}", "auto")
        try:
            result = watch.organizer.organize(watch.root, lambda m: self.report(m, "error"), stop)
            self.report(result.summary(), "error" if result.failed else "auto")
        except Exception as exc:
            log.exception("auto organize")
            self.report(f"自动整理失败 · {exc}", "error")
