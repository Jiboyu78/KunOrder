"""
主窗口 - tkinter 实现
集成系统托盘、手动整理、自动监控整理功能
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# 确保 src 目录在路径中（PyInstaller 打包后需要）
_base = os.path.dirname(os.path.abspath(__file__))
if _base not in sys.path:
    sys.path.insert(0, _base)

from core.manual_organizer import ManualOrganizer
from core.auto_organizer import AutoOrganizer
from gui.settings_dialog import SettingsDialog
from gui.about_dialog import AboutDialog
from utils.logger import get_logger
from utils.helpers import get_resource_path


class MainWindow(tk.Tk):
    """主窗口"""

    def __init__(self, config_manager):
        super().__init__()
        self.config_manager = config_manager
        self.logger = get_logger(__name__)

        # 自动整理器
        self.auto_organizer = AutoOrganizer(config_manager)
        self.auto_organizer.set_log_callback(self._append_log)

        # 系统托盘（延迟初始化，因为需要 Win32 API）
        self._tray_icon = None
        self._init_tray()

        # 手动整理线程引用
        self._organize_thread = None

        # 窗口属性
        self.title("KunOrder - 文件整理工具 v1.0")
        self.geometry("640x440")
        self.minsize(500, 350)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # 构建 UI
        self._init_ui()

        # 日志队列（用于线程安全的日志更新）
        self._log_queue = []
        self._log_lock = threading.Lock()

        # 启动日志刷新定时器
        self._flush_log_queue()

        # 如果配置中启用了自动监控且有监控文件夹，则自动启动
        if self.config_manager.get("auto.enabled", True):
            watch_folders = self.config_manager.get("auto.watch_folders", [])
            if watch_folders:
                self.auto_organizer.start()
                self.auto_btn.config(text="⏹ 关闭自动监控整理")
                self.status_var.set("自动监控已开启")

    def _init_tray(self):
        """初始化系统托盘"""
        try:
            from utils.tray_icon import TrayIcon
            icon_path = get_resource_path(os.path.join("resources", "icon.ico"))
            self._tray_icon = TrayIcon()
            self._tray_icon.on_show = self._tray_show_window
            self._tray_icon.on_quit = self._quit_application
            self._tray_icon.show("KunOrder 文件整理工具", icon_path if os.path.exists(icon_path) else None)
        except Exception as e:
            self.logger.warning(f"系统托盘初始化失败: {str(e)}")
            self._tray_icon = None

    def _init_ui(self):
        """构建界面"""
        # 顶部按钮区域
        btn_frame = ttk.Frame(self, padding=(10, 8))
        btn_frame.pack(fill=tk.X)

        self.manual_btn = ttk.Button(
            btn_frame, text="📁 手动递归整理（日期模式）", command=self._on_manual_organize
        )
        self.manual_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.auto_btn = ttk.Button(
            btn_frame, text="👁 开启自动监控整理", command=self._on_auto_toggle
        )
        self.auto_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.minimize_btn = ttk.Button(
            btn_frame, text="🔽 最小化到状态栏", command=self._minimize_to_tray
        )
        self.minimize_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.settings_btn = ttk.Button(
            btn_frame, text="⚙ 设置", command=self._open_settings
        )
        self.settings_btn.pack(side=tk.LEFT)

        # 分隔线
        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=10)

        # 日志区域
        log_frame = ttk.Frame(self, padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True)

        log_label = ttk.Label(log_frame, text="工作状态:", font=("Microsoft YaHei UI", 9, "bold"))
        log_label.pack(anchor=tk.W)

        # 日志文本框 + 滚动条
        text_frame = ttk.Frame(log_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.log_text = tk.Text(
            text_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            yscrollcommand=scrollbar.set,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#d4d4d4",
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)

        # 底部状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(5, 2))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        # 初始日志
        self._append_log_direct("KunOrder 文件整理工具已启动")
        self._append_log_direct("提示: 点击「手动递归整理」选择文件夹按日期整理")
        self._append_log_direct("提示: 在设置中添加监控文件夹后可开启自动监控")

    # ---- 日志管理 ----

    def _append_log(self, message):
        """线程安全的日志追加（可从任何线程调用）"""
        with self._log_lock:
            self._log_queue.append(message)

    def _append_log_direct(self, message):
        """直接追加日志（仅主线程调用）"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _flush_log_queue(self):
        """定时刷新日志队列到 UI"""
        with self._log_lock:
            messages = self._log_queue[:]
            self._log_queue.clear()

        for msg in messages:
            self._append_log_direct(msg)

        # 每 100ms 刷新一次
        self.after(100, self._flush_log_queue)

    # ---- 手动整理 ----

    def _on_manual_organize(self):
        """手动整理按钮事件"""
        folder_path = filedialog.askdirectory(title="选择要整理的文件夹")
        if folder_path:
            self._start_manual_organize(folder_path)

    def _start_manual_organize(self, folder_path):
        """启动手动整理"""
        self.manual_btn.config(state=tk.DISABLED)
        self.status_var.set(f"正在整理: {folder_path}")
        self._append_log(f"开始整理文件夹: {folder_path}")

        organizer = ManualOrganizer(self.config_manager)
        self._organize_thread = threading.Thread(
            target=self._run_manual_organize,
            args=(organizer, folder_path),
            daemon=True,
        )
        self._organize_thread.start()

    def _run_manual_organize(self, organizer, folder_path):
        """在后台线程中执行手动整理"""
        try:
            organizer.organize(folder_path, self._append_log)
            self.after(0, self._on_manual_finished, True)
        except Exception as e:
            self._append_log(f"错误: {str(e)}")
            self.after(0, self._on_manual_finished, False)

    def _on_manual_finished(self, success):
        """手动整理完成回调（主线程）"""
        self.manual_btn.config(state=tk.NORMAL)
        if success:
            self.status_var.set("手动整理完成")
            self._append_log("手动整理完成!")
        else:
            self.status_var.set("手动整理失败")
            self._append_log("手动整理失败!")

    # ---- 自动监控 ----

    def _on_auto_toggle(self):
        """切换自动监控状态"""
        if self.auto_organizer.is_running():
            # 关闭
            self.auto_organizer.stop()
            self.auto_btn.config(text="👁 开启自动监控整理")
            self.status_var.set("自动监控已关闭")
            self.config_manager.set("auto.enabled", False)
            self.config_manager.save()
        else:
            # 开启
            watch_folders = self.config_manager.get("auto.watch_folders", [])
            if not watch_folders:
                messagebox.showwarning("警告", "请先在设置中添加要监控的文件夹!")
                return

            # 读取防抖间隔
            debounce = self.config_manager.get("auto.debounce_interval", 2.0)
            self.auto_organizer._debounce_interval = debounce

            self.auto_organizer.start()
            self.auto_btn.config(text="⏹ 关闭自动监控整理")
            self.status_var.set("自动监控已开启")
            self.config_manager.set("auto.enabled", True)
            self.config_manager.save()

    # ---- 系统托盘 ----

    def _minimize_to_tray(self):
        """最小化到系统托盘"""
        self.withdraw()
        if self._tray_icon:
            self._tray_icon.show_balloon("KunOrder", "已最小化到状态栏，双击图标恢复窗口")

    def _tray_show_window(self):
        """从托盘恢复窗口（由托盘线程调用）"""
        self.after(0, self._show_window)

    def _show_window(self):
        """显示主窗口"""
        self.deiconify()
        self.lift()
        self.focus_force()

    # ---- 设置和关于 ----

    def _open_settings(self):
        """打开设置对话框"""
        dialog = SettingsDialog(self, self.config_manager)
        self.wait_window(dialog)

        if dialog.result:
            # 设置已更改，如果自动监控正在运行则重启
            if self.auto_organizer.is_running():
                # 读取新的防抖间隔
                debounce = self.config_manager.get("auto.debounce_interval", 2.0)
                self.auto_organizer._debounce_interval = debounce
                self.auto_organizer.restart()
                self._append_log("自动监控已重启以应用新设置")

    # ---- 窗口关闭 ----

    def _on_close(self):
        """窗口关闭事件 - 最小化到托盘而非退出"""
        self._minimize_to_tray()

    def _quit_application(self):
        """完全退出应用（由托盘退出菜单调用）"""
        # 停止自动监控
        if self.auto_organizer.is_running():
            self.auto_organizer.stop()

        # 移除托盘图标
        if self._tray_icon:
            self._tray_icon.hide()

        # 销毁窗口
        self.destroy()