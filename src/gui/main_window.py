"""Application controller. Only this thread may touch Tk or dispatch native commands."""

import logging
import os
import queue
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from tkinter import filedialog, messagebox

from src import WINDOW_TITLE
from src.core.auto_organizer import AutoOrganizer
from src.core.manual_organizer import ManualOrganizer
from src.gui.dashboard import Dashboard
from src.gui.settings import AboutPage, MonitorPage, PreferencesPage
from src.gui.theme import BG, MUTED, NAV, TEAL, WHITE, Theme
from src.gui.window_state import WindowState
from src.utils import startup
from src.utils.helpers import resource

log = logging.getLogger(__name__)
PAGES = {"folder": "文件整理", "pulse": "自动监控", "settings": "偏好设置", "info": "关于"}


class MainWindow(tk.Tk):
    def __init__(self, config):
        super().__init__()
        self.withdraw()
        self.settings = config
        self.title(WINDOW_TITLE)
        self.theme = Theme(self)
        self.iconphoto(True, self.theme.image("logo"))
        p = self.theme.px
        self.geometry(f"{p(982)}x{p(668)}")
        self.minsize(p(852), p(600))
        self.configure(bg=BG)
        self.events = queue.SimpleQueue()
        self.logs = queue.Queue(maxsize=1000)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="KunOrder-files")
        self.monitor = AutoOrganizer(config, self.executor, self.report)
        self.job = None
        self.scanning = False
        self.cancelled = threading.Event()
        self.closing = False
        self.flash_timer = None
        self.tray = self._make_tray()
        self.state_control = WindowState(self, config, self.tray, self.quit_app)
        self._layout()
        self.bind("<Control-o>", lambda _e: self.choose())
        self.bind("<Control-q>", lambda _e: self.quit_app())
        self.report("已就绪，选择文件夹即可预览整理结果。")
        if os.name == "nt" and not (self.tray and self.tray.visible):
            self.report("系统托盘不可用。最小化将保留任务栏按钮，关闭窗口将退出。", "error")
        if config.warning:
            self.report(config.warning, "error")
        self.after(30, self._process)
        self.after(400, self._status)
        self.after(12000, self._heartbeat)

    def _make_tray(self):
        if os.name == "nt":
            try:
                from src.utils.tray_icon import TrayIcon

                return TrayIcon(
                    lambda command: self.events.put((command, None)), resource("resources/icon.ico")
                )
            except Exception:
                log.exception("Windows tray initialization")
        return None

    def _layout(self):
        t, p = self.theme, self.theme.px
        sidebar = tk.Frame(self, bg=NAV, width=p(188))
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg=NAV)
        brand.pack(fill="x", padx=p(18), pady=(p(28), p(38)))
        t.label(brand, image=t.image("logo")).pack(side="left")
        t.label(brand, "KunOrder", 20, True, WHITE).pack(side="left", padx=(p(9), 0))
        self.nav = {}
        for key in ("folder", "pulse", "settings"):
            self._nav_button(sidebar, key)
        bottom = tk.Frame(sidebar, bg=NAV)
        bottom.pack(side="bottom", fill="x", pady=(0, p(18)))
        self._nav_button(bottom, "info")
        t.button(bottom, "退出应用", self.quit_app, "Nav", "power-light").pack(
            fill="x", padx=p(13), pady=p(3)
        )
        tk.Frame(sidebar, bg="#294756", height=1).pack(side="bottom", fill="x", padx=p(23), pady=p(12))
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=p(28), pady=(p(22), p(24)))
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", pady=(0, p(18)))
        self.heading = t.label(header, size=25, bold=True)
        self.heading.pack(side="left")
        self.notice = t.label(header, size=13, color=TEAL)
        self.notice.pack(side="left", padx=p(12))
        self.tray_button = t.button(
            header,
            "收起到托盘" if self.tray else "最小化",
            self.state_control.minimize,
            "Plain",
            "tray-green",
        )
        self.tray_button.pack(side="right")
        self.indicator = t.label(header, "●   监控已关闭", 13, color=MUTED)
        self.indicator.pack(side="right", padx=(0, p(18)))
        self.content = tk.Frame(main, bg=BG)
        self.content.pack(fill="both", expand=True)
        self.home = Dashboard(self)
        self.monitor_page = MonitorPage(self)
        self.pages = {
            "folder": self.home,
            "pulse": self.monitor_page,
            "settings": PreferencesPage(self),
            "info": AboutPage(self),
        }
        self.page = None
        self.navigate("folder")

    def _nav_button(self, parent, key):
        button = self.theme.button(parent, PAGES[key], lambda: self.navigate(key), "Nav", key + "-light")
        button.pack(fill="x", padx=self.theme.px(13), pady=self.theme.px(3))
        self.nav[key] = button

    def navigate(self, page):
        if self.page:
            self.pages[self.page].pack_forget()
            self.nav[self.page].configure(style="Nav.TButton", image=self.theme.image(self.page + "-light"))
        self.page = page
        self.nav[page].configure(style="Current.TButton", image=self.theme.image(page + "-white"))
        self.heading.configure(text=PAGES[page])
        self.pages[page].pack(fill="both", expand=True)
        self.notice.configure(text="")
        if page == "folder":
            self.home.sync()

    def start(self, minimized=False, manual=None, preview=None, auto=True):
        self.state_control.start(minimized and not preview)
        if auto and self.settings.get("auto.enabled"):
            self.monitor.start()
        if manual or preview:
            self.submit(manual or preview, preview=bool(preview))

    def report(self, message, kind="info"):
        log.log(logging.WARNING if kind == "error" else logging.INFO, "%s", message)
        try:
            self.logs.put_nowait((datetime.now().strftime("%H:%M:%S"), message, kind))
        except queue.Full:
            pass  # Keep the disk log complete without unbounded Tk backlog.

    def flash(self, text):
        self.notice.configure(text=text)
        if self.flash_timer:
            self.after_cancel(self.flash_timer)
        self.flash_timer = self.after(3500, lambda: self.notice.configure(text=""))

    def save(self, changes):
        startup_changed = False
        before = (self.settings.get("auto"), self.settings.get("manual"))
        try:
            if "general.auto_start" in changes and os.name == "nt":
                previous = startup.read()
                enabled = changes["general.auto_start"]
                if bool(previous) != enabled or (enabled and previous != startup.command()):
                    startup.write(startup.command() if enabled else None)
                    startup_changed = True
            self.settings.save(changes)
        except (ValueError, OSError) as exc:
            if startup_changed:
                try:
                    startup.write(previous)
                except OSError as rollback:
                    self.report(f"未能还原登录启动项 · {rollback}", "error")
            messagebox.showerror("无法保存设置", str(exc), parent=self)
            return False
        self.home.sync()
        after = (self.settings.get("auto"), self.settings.get("manual"))
        if before[1] != after[1]:
            if self.scanning:
                self.cancel()
            if self.home.review.plan is not None:
                self.home.finish_review()
                self.report("整理规则已更改，请重新选择文件夹生成预览。")
        if before != after or ("auto.enabled" in changes and not self.monitor.is_running()):
            self.monitor.stop()
            if self.settings.get("auto.enabled"):
                self.monitor.start()
        return True

    def choose(self):
        if self.job or self.closing or self.home.review.plan is not None:
            self.navigate("folder")
            return
        folder = filedialog.askdirectory(title="选择要整理的文件夹", mustexist=True, parent=self)
        if folder and not self.closing:
            self.navigate("folder")
            self.submit(folder, preview=True)

    def confirm(self):
        plan = self.home.review.plan
        if plan:
            self.home.finish_review()
            self.submit(plan.root, plan=plan)

    def submit(self, folder, *, preview=False, plan=None):
        if self.job or self.closing:
            return
        self.scanning = preview
        self.cancelled = threading.Event()
        self.home.working("正在扫描文件夹…" if preview else "正在整理文件…")
        self.report(f"{'扫描' if preview else '整理'} · {folder}")
        organizer = ManualOrganizer(self.settings)

        def warning(message):
            self.report(message, "error")

        def progress(count, total):
            self.events.put(("progress", (count, total)))

        if plan:
            self.job = self.executor.submit(organizer.execute, plan, warning, self.cancelled, progress)
        elif preview:
            self.job = self.executor.submit(organizer.plan, folder, warning, self.cancelled)
        else:
            self.job = self.executor.submit(organizer.organize, folder, warning, self.cancelled, progress)
        self.job.add_done_callback(
            lambda future: self.events.put(("planned" if preview else "done", future))
        )

    def cancel(self):
        self.cancelled.set()
        self.home.cancel.state(["disabled"])
        self.home.progress_label.configure(text="正在取消，等待当前文件处理完成…")

    def _finished(self, kind, future):
        self.job = None
        self.scanning = False
        self.home.working()
        try:
            result = future.result()
        except Exception as exc:
            log.exception("manual job")
            self.report(f"操作失败 · {exc}", "error")
            return
        if kind == "planned":
            if self.cancelled.is_set():
                self.report("已取消扫描")
            elif result.items:
                self.home.preview(result)
            else:
                self.report(
                    f"没有待整理文件  ·  跳过 {result.skipped}  ·  失败 {result.failed}",
                    "error" if result.failed else "info",
                )
        else:
            self.report(result.summary(), "error" if result.failed else "ok")

    def _process(self):
        for _ in range(100):
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "quit":
                self.quit_app()
                return
            if kind == "show":
                self.state_control.restore()
            elif kind == "refresh":
                self.state_control.refresh()
            elif kind == "progress":
                self.home.set_progress(*data)
            else:
                self._finished(kind, data)
        for _ in range(40):
            try:
                self.home.append(*self.logs.get_nowait())
            except queue.Empty:
                break
        if not self.closing:
            self.after(75, self._process)

    def _status(self):
        count = self.monitor.active
        status = f"监控中  ·  {count} 个目录" if count else "监控已关闭"
        self.indicator.configure(text="●   " + status, fg=TEAL if count else MUTED)
        self.monitor_page.update_status()
        if not self.closing:
            self.after(750, self._status)

    def _heartbeat(self):
        if self.tray and (self.state_control.hidden or not self.tray.visible):
            self.state_control.refresh()
        if not self.closing:
            self.after(12000, self._heartbeat)

    def quit_app(self):
        if self.closing:
            return
        self.closing = True
        self.cancelled.set()
        self.monitor.stop()
        if self.tray:
            self.tray.close()
        if self.job:
            self.job.cancel()
        self.executor.shutdown(wait=False)
        self.destroy()
