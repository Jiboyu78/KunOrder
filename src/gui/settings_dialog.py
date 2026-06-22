"""
设置对话框 - tkinter 实现
包含手动整理、自动整理、通用设置和关于标签页
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# 确保 src 目录在路径中（PyInstaller 打包后需要）
_base = os.path.dirname(os.path.abspath(__file__))
if _base not in sys.path:
    sys.path.insert(0, _base)

from gui.about_dialog import APP_NAME, APP_VERSION, APP_DEVELOPER


class SettingsDialog(tk.Toplevel):
    """设置对话框，使用标签页组织不同设置"""

    def __init__(self, parent, config_manager):
        super().__init__(parent)
        self.config_manager = config_manager
        self.result = False  # 用户是否点击了确定

        self.title("设置")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.geometry("520x480")
        self._center_window(parent)

        self._init_ui()
        self._load_settings()

    def _center_window(self, parent):
        """将对话框居中于父窗口"""
        self.update_idletasks()
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
        x = parent_x + (parent_w - 520) // 2
        y = parent_y + (parent_h - 480) // 2
        self.geometry(f"+{x}+{y}")

    def _init_ui(self):
        # 标签页控件
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 0))

        # 手动整理设置标签
        self.manual_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.manual_frame, text="手动整理")
        self._init_manual_tab()

        # 自动整理设置标签
        self.auto_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.auto_frame, text="自动整理")
        self._init_auto_tab()

        # 通用设置标签
        self.general_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.general_frame, text="通用")
        self._init_general_tab()

        # 关于标签
        self.about_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.about_frame, text="关于")
        self._init_about_tab()

        # 底部按钮
        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="确定", command=self._on_ok).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="取消", command=self.destroy).pack(side=tk.RIGHT)

    # ---- 手动整理设置 ----

    def _init_manual_tab(self):
        # 日期格式
        row1 = ttk.Frame(self.manual_frame)
        row1.pack(fill=tk.X, pady=5)
        ttk.Label(row1, text="日期格式:").pack(side=tk.LEFT)
        self.date_format_var = tk.StringVar()
        self.date_format_entry = ttk.Entry(row1, textvariable=self.date_format_var, width=20)
        self.date_format_entry.pack(side=tk.LEFT, padx=(10, 0))
        ttk.Label(row1, text="(默认: %Y-%m-%d)", foreground="gray").pack(side=tk.LEFT, padx=(10, 0))

        # 保留原文件
        self.keep_original_var = tk.BooleanVar()
        ttk.Checkbutton(
            self.manual_frame,
            text="保留原文件（复制而非移动）",
            variable=self.keep_original_var,
        ).pack(anchor=tk.W, pady=5)

        # 排除扩展名
        row2 = ttk.Frame(self.manual_frame)
        row2.pack(fill=tk.X, pady=5)
        ttk.Label(row2, text="排除文件类型:").pack(anchor=tk.W)
        self.exclude_extensions_var = tk.StringVar()
        ttk.Entry(row2, textvariable=self.exclude_extensions_var, width=50).pack(fill=tk.X, pady=(5, 0))
        ttk.Label(row2, text="多个扩展名用逗号分隔，例如: .tmp, .log, .exe", foreground="gray").pack(anchor=tk.W)

    # ---- 自动整理设置 ----

    def _init_auto_tab(self):
        # 启用自动监控
        self.auto_enabled_var = tk.BooleanVar()
        ttk.Checkbutton(
            self.auto_frame,
            text="启用自动监控整理",
            variable=self.auto_enabled_var,
        ).pack(anchor=tk.W, pady=(0, 10))

        # 监控文件夹列表
        folder_label = ttk.Label(self.auto_frame, text="监控文件夹:", font=("Microsoft YaHei UI", 9, "bold"))
        folder_label.pack(anchor=tk.W, pady=(0, 5))

        # 列表和按钮
        list_frame = ttk.Frame(self.auto_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        # 文件夹列表
        list_scroll = ttk.Scrollbar(list_frame)
        list_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.folder_listbox = tk.Listbox(
            list_frame,
            yscrollcommand=list_scroll.set,
            height=8,
            font=("Consolas", 9),
        )
        self.folder_listbox.pack(fill=tk.BOTH, expand=True)
        list_scroll.config(command=self.folder_listbox.yview)

        # 添加/删除按钮
        btn_frame = ttk.Frame(self.auto_frame)
        btn_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Button(btn_frame, text="添加文件夹", command=self._add_watch_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="删除选中", command=self._remove_watch_folder).pack(side=tk.LEFT)

        # 防抖间隔
        debounce_frame = ttk.Frame(self.auto_frame)
        debounce_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(debounce_frame, text="防抖间隔（秒）:").pack(side=tk.LEFT)
        self.debounce_interval_var = tk.StringVar(value="2.0")
        ttk.Entry(debounce_frame, textvariable=self.debounce_interval_var, width=10).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Label(debounce_frame, text="检测到新文件后等待的时间，避免频繁触发", foreground="gray").pack(side=tk.LEFT)

    # ---- 通用设置 ----

    def _init_general_tab(self):
        self.start_minimized_var = tk.BooleanVar()
        ttk.Checkbutton(
            self.general_frame,
            text="启动时最小化到状态栏",
            variable=self.start_minimized_var,
        ).pack(anchor=tk.W, pady=5)

        self.auto_start_var = tk.BooleanVar()
        ttk.Checkbutton(
            self.general_frame,
            text="开机自动启动",
            variable=self.auto_start_var,
        ).pack(anchor=tk.W, pady=5)

    # ---- 关于标签 ----

    def _init_about_tab(self):
        center_frame = ttk.Frame(self.about_frame)
        center_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(center_frame, text=APP_NAME, font=("Microsoft YaHei UI", 16, "bold")).pack(pady=(20, 5))
        ttk.Label(center_frame, text=f"版本: {APP_VERSION}", font=("Microsoft YaHei UI", 10)).pack(pady=5)
        ttk.Label(center_frame, text=f"开发者: {APP_DEVELOPER}", font=("Microsoft YaHei UI", 10)).pack(pady=5)

        ttk.Separator(center_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10, padx=30)

        ttk.Label(
            center_frame,
            text="一款轻量高效的 Windows 文件整理工具\n"
                 "支持手动按上次修改日期递归整理\n"
                 "和自动监控按日期整理",
            font=("Microsoft YaHei UI", 9),
            justify=tk.CENTER,
        ).pack(pady=10)

    # ---- 数据加载与保存 ----

    def _load_settings(self):
        """从配置加载到界面"""
        # 手动整理
        self.date_format_var.set(self.config_manager.get("manual.date_format", "%Y-%m-%d"))
        self.keep_original_var.set(self.config_manager.get("manual.keep_original", False))
        exclude_extensions = self.config_manager.get("manual.exclude_extensions", [])
        self.exclude_extensions_var.set(", ".join(exclude_extensions))

        # 自动整理
        self.auto_enabled_var.set(self.config_manager.get("auto.enabled", True))
        watch_folders = self.config_manager.get("auto.watch_folders", [])
        self.folder_listbox.delete(0, tk.END)
        for folder in watch_folders:
            self.folder_listbox.insert(tk.END, folder)
        debounce = self.config_manager.get("auto.debounce_interval", 2.0)
        self.debounce_interval_var.set(str(debounce))

        # 通用
        self.start_minimized_var.set(self.config_manager.get("general.start_minimized", False))
        self.auto_start_var.set(self.config_manager.get("general.auto_start", False))

    def _save_settings(self):
        """从界面保存到配置"""
        # 手动整理
        self.config_manager.set("manual.date_format", self.date_format_var.get())
        self.config_manager.set("manual.keep_original", self.keep_original_var.get())

        exclude_text = self.exclude_extensions_var.get()
        exclude_extensions = [ext.strip() for ext in exclude_text.split(",") if ext.strip()]
        self.config_manager.set("manual.exclude_extensions", exclude_extensions)

        # 自动整理
        self.config_manager.set("auto.enabled", self.auto_enabled_var.get())
        watch_folders = list(self.folder_listbox.get(0, tk.END))
        self.config_manager.set("auto.watch_folders", watch_folders)

        try:
            debounce = float(self.debounce_interval_var.get())
            if debounce < 0.1:
                debounce = 0.1
            self.config_manager.set("auto.debounce_interval", debounce)
        except ValueError:
            self.config_manager.set("auto.debounce_interval", 2.0)

        # 通用
        self.config_manager.set("general.start_minimized", self.start_minimized_var.get())
        self.config_manager.set("general.auto_start", self.auto_start_var.get())

        # 保存到文件
        self.config_manager.save()

    # ---- 事件处理 ----

    def _add_watch_folder(self):
        """添加监控文件夹"""
        folder_path = filedialog.askdirectory(title="选择要监控的文件夹")
        if folder_path:
            # 检查是否已添加
            existing = list(self.folder_listbox.get(0, tk.END))
            if folder_path not in existing:
                self.folder_listbox.insert(tk.END, folder_path)

    def _remove_watch_folder(self):
        """删除选中的监控文件夹"""
        selection = self.folder_listbox.curselection()
        if selection:
            self.folder_listbox.delete(selection[0])

    def _on_ok(self):
        """确定按钮事件"""
        self._save_settings()
        self.result = True
        self.destroy()