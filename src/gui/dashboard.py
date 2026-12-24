"""Manual organization, review and session activity."""

import tkinter as tk
from datetime import datetime
from tkinter import font, ttk

from src.core.config_manager import date_folder
from src.gui.theme import BG, INK, MINT, MUTED, RED, RULE, TEAL, WHITE, scrollable


class Dashboard(tk.Frame):
    def __init__(self, app):
        super().__init__(app.content, bg=BG)
        self.app = app
        t, p = app.theme, app.theme.px
        self.hero = t.card(self, MINT, 0)
        self.hero.pack(fill="x")
        art = t.label(self.hero, image=t.image("hero"))
        art.place(relx=0.98, rely=0.5, anchor="e")
        desc = tk.Frame(self.hero, bg=MINT)
        desc.pack(side="left", padx=p(26), pady=p(26))
        t.label(desc, "按修改日期归档", 24, True).pack(anchor="w")
        t.label(desc, "包含所有子文件夹，确认预览后再整理。", 14, color="#426863").pack(
            anchor="w", pady=(p(7), p(20))
        )
        self.choose = t.button(desc, "选择文件夹", app.choose, icon="folder-white")
        self.choose.pack(anchor="w")
        self.rules = t.card(self, pad=18)
        self.rules.pack(fill="x")
        t.button(self.rules, "调整规则", lambda: app.navigate("settings"), "Link", "settings-green").pack(
            side="right"
        )
        self.values = []
        for index, label in enumerate(("整理方式", "目录示例", "排除后缀")):
            if index:
                tk.Frame(self.rules, width=1, bg=RULE).pack(side="left", fill="y", pady=p(5))
            field = tk.Frame(self.rules, bg=WHITE)
            field.pack(side="left", fill="x", expand=True, padx=(p(6 if not index else 24), p(10)))
            t.label(field, label, 12, color=MUTED).pack(anchor="w")
            value = t.label(field, size=15, bold=True)
            value.pack(anchor="w", pady=(p(3), 0))
            self.values.append(value)
        self.sync()

        self.busy = t.card(self, pad=15)
        self.cancel = t.button(self.busy, "取消任务", app.cancel, "Soft")
        self.cancel.pack(side="right")
        self.progress_label = t.label(self.busy, "正在扫描", bold=True)
        self.progress_label.pack(anchor="w")
        self.progress = ttk.Progressbar(self.busy, mode="indeterminate")
        self.progress.pack(fill="x", pady=(p(8), 0), padx=(0, p(18)))

        self.activity = t.card(self, pad=18)
        self.activity.pack(fill="both", expand=True, pady=(p(16), 0))
        row = tk.Frame(self.activity, bg=WHITE)
        row.pack(fill="x")
        t.label(row, "活动记录", 17, True).pack(side="left")
        t.button(row, "清空", self.clear, "Link").pack(side="right")
        t.line(self.activity, 6)
        box = tk.Frame(self.activity, bg=WHITE)
        box.pack(fill="both", expand=True, pady=(p(4), 0))
        self.log = tk.Text(
            box,
            height=3,
            width=1,
            font=t.font(13),
            wrap="char",
            state="disabled",
            bg=WHITE,
            fg=INK,
            bd=0,
            highlightthickness=0,
            padx=p(2),
            spacing1=p(6),
            spacing3=p(6),
            selectbackground="#b4e6da",
        )
        scrollable(self.log)
        self.log.tag_configure("time", foreground=MUTED, font=("Consolas", -p(13)))
        for kind, color in (("info", MUTED), ("auto", "#32699b"), ("ok", TEAL), ("error", RED)):
            self.log.tag_configure(kind, foreground=color, font=t.font(13, True))
        self.review = Review(self, app)

    def sync(self):
        config = self.app.settings
        self.values[0].configure(text="复制文件" if config.get("manual.keep_original") else "移动文件")
        example = date_folder(config.get("manual.date_format"), datetime.now())
        self.values[1].configure(text=example if len(example) <= 15 else example[:13] + "…")
        self.values[2].configure(text=f"{len(config.get('manual.exclude_extensions'))} 种")

    def append(self, stamp, message, kind):
        badge = {"ok": "完成", "error": "注意", "auto": "监控", "info": "系统"}[kind]
        log = self.log
        scroll = log.yview()[1] > 0.99 or not log.winfo_ismapped()
        log.configure(state="normal")
        log.insert("end", stamp + "   ", "time", badge + "   ", kind, message + "\n", ())
        if int(log.index("end-1c").split(".")[0]) > 501:
            log.delete("1.0", "2.0")
        if scroll:
            log.see("end")
        log.configure(state="disabled")

    def clear(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def working(self, message=None):
        self.review.pack_forget()
        self.progress.stop()
        self.busy.pack_forget()
        if not self.hero.winfo_manager():
            self.hero.pack(fill="x", before=self.activity)
            self.rules.pack(fill="x", before=self.activity)
        if message:
            self.busy.pack(fill="x", before=self.activity, pady=(self.app.theme.px(12), 0))
            self.progress_label.configure(text=message)
            self.progress.configure(mode="indeterminate")
            self.progress.start(15)
            self.cancel.state(["!disabled"])
        self.choose.state(["disabled" if message else "!disabled"])

    def set_progress(self, count, total):
        self.progress.stop()
        self.progress.configure(mode="determinate", maximum=total, value=count)
        self.progress_label.configure(text=f"正在整理    {count} / {total}")

    def preview(self, plan):
        self.working()
        self.hero.pack_forget()
        self.rules.pack_forget()
        self.activity.pack_forget()
        self.review.populate(plan)
        self.review.pack(fill="both", expand=True)

    def finish_review(self):
        self.review.reset()
        self.review.pack_forget()
        self.activity.pack(fill="both", expand=True, pady=(self.app.theme.px(16), 0))
        self.working()


class Review(tk.Frame):
    PAGE = 200

    def __init__(self, parent, app):
        t, p = app.theme, app.theme.px
        super().__init__(parent, bg=WHITE, padx=p(20), pady=p(20))
        self.plan = None
        self.page = 0
        self.heading = t.label(self, size=17, bold=True)
        self.heading.pack(anchor="w")
        self.path = t.label(self, size=13, color=MUTED)
        self.path.pack(anchor="w", pady=(p(5), p(15)))
        footer = tk.Frame(self, bg=WHITE)
        footer.pack(fill="x", side="bottom", pady=(p(12), 0))
        self.apply = t.button(footer, "确认整理", app.confirm, icon="check-white")
        self.apply.pack(side="right")
        t.button(footer, "取消", parent.finish_review, "Soft").pack(side="right", padx=p(10))
        self.prev = t.button(footer, "上一页", lambda: self._show(self.page - 1), "Link")
        self.prev.pack(side="left")
        self.page_number = t.label(footer, size=13, color=MUTED)
        self.page_number.pack(side="left")
        self.next = t.button(footer, "下一页", lambda: self._show(self.page + 1), "Link")
        self.next.pack(side="left")

        box = tk.Frame(self, bg=WHITE)
        box.pack(fill="both", expand=True)
        self.table = ttk.Treeview(box, columns=("source", "target"), show="headings", height=5)
        for key, name in (("source", "原位置"), ("target", "整理后")):
            self.table.heading(key, text=name, anchor="w")
            self.table.column(key, width=p(275), minwidth=p(200))
        self.measure = font.Font(self, font=t.font(13)).measure
        self.min_width = p(260)
        scrollable(self.table, horizontal=True)
        self.table.tag_configure("conflict", foreground=TEAL)

    def populate(self, plan):
        self.plan = plan
        action = "复制" if plan.copy else "移动"
        self.heading.configure(
            text=f"预览  ·  {action} {len(plan.items)} 项    重名 {plan.renamed}    "
            f"跳过 {plan.skipped}    失败 {plan.failed}"
        )
        self.path.configure(text=str(plan.root))
        self.apply.configure(text=f"  确认{action}")
        self._show(0)

    def _show(self, page):
        self.page = page
        plan = self.plan
        count = (len(plan.items) + self.PAGE - 1) // self.PAGE
        self.page_number.configure(text=f"  {page + 1} / {count}  ")
        self.prev.state(["disabled" if page == 0 else "!disabled"])
        self.next.state(["disabled" if page + 1 >= count else "!disabled"])
        self.table.delete(*self.table.get_children())
        widths = [self.min_width, self.min_width]
        for item in plan.items[page * self.PAGE : (page + 1) * self.PAGE]:
            paths = tuple(str(path.relative_to(plan.root)) for path in (item.source, item.target))
            for index, value in enumerate(paths):
                widths[index] = max(widths[index], self.measure(value) + 24)
            self.table.insert(
                "", "end", values=paths, tags=("conflict",) if item.source.name != item.target.name else ()
            )
        for key, width in zip(("source", "target"), widths):
            self.table.column(key, width=width, minwidth=width)
        self.table.yview_moveto(0)

    def reset(self):
        self.table.delete(*self.table.get_children())
        self.plan = None
