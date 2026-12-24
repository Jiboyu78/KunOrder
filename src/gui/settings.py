"""Monitoring, preferences and application information pages."""

import os
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from src import DEVELOPER, PROJECT_URL, VERSION
from src.core.config_manager import date_folder
from src.core.manual_organizer import checked_root
from src.gui.theme import BG, MINT, MUTED, RED, TEAL, WHITE, scrollable
from src.utils import startup
from src.utils.helpers import data_dir


class MonitorPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.content, bg=BG)
        self.app = app
        t, p = app.theme, app.theme.px
        self.wait = tk.StringVar(value=str(app.settings.get("auto.debounce_interval")))
        header = t.card(self, MINT)
        header.pack(fill="x")
        self.toggle = t.button(header, "开始监控", self._toggle, icon="pulse-white")
        self.toggle.pack(side="right")
        self.title = t.label(header, size=18, bold=True)
        self.title.pack(anchor="w")
        t.label(header, "一级目录出现新文件后，按当前规则递归整理整个文件夹。", 13, color=MUTED).pack(
            anchor="w", pady=(p(8), 0)
        )

        card = t.card(self)
        card.pack(fill="both", expand=True, pady=(p(15), 0))
        row = tk.Frame(card, bg=WHITE)
        row.pack(fill="x")
        t.label(row, "监控文件夹", 16, True).pack(side="left")
        t.button(row, "添加文件夹", self.add, "Soft", "plus-green").pack(side="right")
        t.button(row, "移除选中", self.remove, "Link").pack(side="right", padx=p(8))

        footer = tk.Frame(card, bg=WHITE)
        footer.pack(side="bottom", fill="x")
        t.label(footer, "写入稳定后等待").pack(side="left")
        t.entry(footer, self.wait, 7).pack(side="left", padx=p(10))
        t.label(footer, "秒", color=MUTED).pack(side="left")
        t.button(footer, "保存更改", self.save, "Soft").pack(side="right")
        t.label(card, "移除只会停止监控，不会删除文件。", 13, color=MUTED).pack(
            side="bottom", anchor="w", pady=(p(10), p(14))
        )
        box = tk.Frame(card, bg=BG)
        box.pack(fill="both", expand=True, pady=(p(10), 0))
        self.folders = tk.Listbox(
            box,
            font=t.font(),
            height=4,
            relief="flat",
            bg=BG,
            fg=TEAL,
            selectbackground="#c3e8e1",
            selectforeground=TEAL,
            highlightthickness=0,
            exportselection=False,
            activestyle="none",
        )
        scrollable(self.folders, horizontal=True)
        for folder in app.settings.get("auto.watch_folders"):
            self.folders.insert("end", folder)
        self.update_status()

    def update_status(self):
        monitor = self.app.monitor
        running = monitor.is_running()
        self.toggle.configure(text="  停止监控" if running else "  开始监控")
        text = f"正在监控 {monitor.active} 个文件夹" if monitor.active else "正在连接文件夹"
        self.title.configure(text=text if running else "自动监控已关闭")

    def add(self):
        folder = filedialog.askdirectory(parent=self, title="添加监控文件夹", mustexist=True)
        if not folder:
            return
        try:
            root = checked_root(folder)
            if any(
                root == Path(path) or root in Path(path).parents or Path(path) in root.parents
                for path in self.folders.get(0, "end")
            ):
                raise ValueError("该目录与现有监控范围重叠，请只保留其中一个")
            self.folders.insert("end", str(root))
            self.folders.see("end")
        except (ValueError, OSError) as exc:
            messagebox.showwarning("无法添加文件夹", str(exc), parent=self)

    def remove(self):
        selected = self.folders.curselection()
        if selected:
            self.folders.delete(selected[0])

    def _toggle(self):
        if self.app.monitor.is_running():
            self.app.monitor.stop()
            self.app.save({"auto.enabled": False})
            self.app.report("已停止自动监控", "auto")
        else:
            self.save(enable=True)
        self.update_status()

    def save(self, enable=None):
        folders = list(self.folders.get(0, "end"))
        if enable and not folders:
            messagebox.showinfo("监控文件夹", "请先添加要监控的文件夹。", parent=self)
            return
        try:
            interval = float(self.wait.get())
        except ValueError:
            messagebox.showwarning("等待时间无效", "请输入 0.1 至 3600 之间的秒数。", parent=self)
            return
        if enable is None:
            enable = self.app.monitor.is_running() and bool(folders)
        if self.app.save(
            {"auto.enabled": enable, "auto.watch_folders": folders, "auto.debounce_interval": interval}
        ):
            self.app.flash("监控设置已保存")
        self.update_status()


class PreferencesPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.content, bg=BG)
        self.app = app
        t, p = app.theme, app.theme.px
        self.pattern = tk.StringVar(value=app.settings.get("manual.date_format"))
        self.exclude = tk.StringVar(value=", ".join(app.settings.get("manual.exclude_extensions")))
        self.flags = {}
        card = t.card(self, pad=20)
        card.pack(fill="x")
        t.label(card, "整理规则", 17, True).pack(anchor="w")
        row = tk.Frame(card, bg=WHITE)
        row.pack(fill="x", pady=(p(12), p(8)))
        t.label(row, "目录格式").pack(side="left")
        t.entry(row, self.pattern).pack(side="left", padx=p(14))
        self.sample = t.label(row, color=TEAL)
        self.sample.pack(side="left")
        self.pattern.trace_add("write", self._example)
        self._example()
        row = tk.Frame(card, bg=WHITE)
        row.pack(fill="x", pady=(0, p(8)))
        t.label(row, "排除后缀").pack(side="left", padx=(0, p(14)))
        t.entry(row, self.exclude).pack(side="left", fill="x", expand=True)
        t.label(card, "用逗号分隔多个后缀。手动整理和自动监控共用这些规则。", 13, color=MUTED).pack(
            anchor="w", pady=(0, p(6))
        )
        self._check(card, "manual.keep_original", "保留原文件，将副本放进日期目录")
        general = t.card(self, pad=20)
        general.pack(fill="x", pady=(p(14), 0))
        t.label(general, "窗口与启动", 17, True).pack(anchor="w", pady=(0, p(7)))
        self._check(general, "general.minimize_to_tray", "点击最小化按钮时收起到托盘")
        self._check(general, "general.close_to_tray", "关闭窗口时收起到托盘，继续后台运行")
        self._check(general, "general.start_minimized", "启动时最小化")
        self._check(general, "general.auto_start", "登录 Windows 后自动启动")
        t.button(self, "保存设置", self.save, icon="check-white").pack(anchor="e", pady=(p(13), 0))

    def _check(self, frame, key, caption):
        variable = tk.BooleanVar(value=self.app.settings.get(key))
        widget = ttk.Checkbutton(frame, text=caption, variable=variable)
        widget.pack(anchor="w")
        if key == "general.auto_start":
            if os.name == "nt":
                try:
                    variable.set(bool(startup.read()))
                except OSError as exc:
                    self.app.report(f"读取登录启动项失败 · {exc}", "error")
                    widget.state(["disabled"])
            else:
                widget.state(["disabled"])
        self.flags[key] = variable

    def _example(self, *_):
        try:
            name = date_folder(self.pattern.get(), datetime.now())
            self.sample.configure(text=f"示例   {name}", fg=TEAL)
        except ValueError:
            self.sample.configure(text="请输入有效的日期格式", fg=RED)

    def save(self):
        changes = {key: var.get() for key, var in self.flags.items()}
        changes["manual.date_format"] = self.pattern.get().strip()
        changes["manual.exclude_extensions"] = self.exclude.get().replace("，", ",").split(",")
        if self.app.save(changes):
            self.exclude.set(", ".join(self.app.settings.get("manual.exclude_extensions")))
            self.pattern.set(self.app.settings.get("manual.date_format"))
            self.app.flash("偏好设置已保存")


class AboutPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.content, bg=BG)
        t, p = app.theme, app.theme.px
        card = t.card(self, pad=28)
        card.pack(fill="both", expand=True)
        t.label(card, image=t.image("logo")).pack(anchor="w", pady=(p(8), p(14)))
        t.label(card, f"KunOrder  {VERSION}", 26, True).pack(anchor="w")
        t.label(card, "按文件的上次修改时间整理目录。所有文件操作均在本机完成。", color=MUTED).pack(
            anchor="w", pady=p(10)
        )
        t.line(card, 15)
        for text in (
            f"开发者    {DEVELOPER}",
            "采用 MIT 许可证  ·  本软件使用 AI 辅助开发",
            "使用 Ctrl+O 选择文件夹，Ctrl+Q 完全退出。",
        ):
            t.label(card, text, color=MUTED).pack(anchor="w", pady=p(5))
        actions = tk.Frame(card, bg=WHITE)
        actions.pack(anchor="w", pady=p(18))
        t.button(actions, "访问项目主页", lambda: webbrowser.open(PROJECT_URL), "Soft").pack(side="left")
        if os.name == "nt":
            t.button(actions, "打开配置与日志目录", lambda: os.startfile(data_dir()), "Link").pack(
                side="left", padx=p(12)
            )
