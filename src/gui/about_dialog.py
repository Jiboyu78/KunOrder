"""
关于对话框 - tkinter 实现
"""

import tkinter as tk
from tkinter import ttk


APP_NAME = "KunOrder"
APP_VERSION = "1.0"
APP_DEVELOPER = "LNSSY 2801 Zheng Boyu"



class AboutDialog(tk.Toplevel):
    """关于对话框"""

    def __init__(self, parent):
        super().__init__(parent)
        self.title(f"关于 {APP_NAME}")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # 居中显示
        self.geometry("380x280")
        self._center_window(parent)

        self._init_ui()

    def _center_window(self, parent):
        """将对话框居中于父窗口"""
        self.update_idletasks()
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
        x = parent_x + (parent_w - 380) // 2
        y = parent_y + (parent_h - 280) // 2
        self.geometry(f"+{x}+{y}")

    def _init_ui(self):
        # 主框架
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 软件名称
        title_label = ttk.Label(main_frame, text=APP_NAME, font=("Microsoft YaHei UI", 18, "bold"))
        title_label.pack(pady=(0, 5))

        # 版本
        version_label = ttk.Label(main_frame, text=f"版本: {APP_VERSION}", font=("Microsoft YaHei UI", 10))
        version_label.pack(pady=(0, 5))

        # 开发者
        developer_label = ttk.Label(main_frame, text=f"开发者: {APP_DEVELOPER}", font=("Microsoft YaHei UI", 10))
        developer_label.pack(pady=(0, 15))

        # 分隔线
        separator = ttk.Separator(main_frame, orient=tk.HORIZONTAL)
        separator.pack(fill=tk.X, pady=5)

        # 描述
        desc_label = ttk.Label(
            main_frame,
            text="一款轻量高效的 Windows 文件整理工具\n"
                 "支持按日期手动或自动整理文件\n"
                 "本软件使用AI辅助开发",
            font=("Microsoft YaHei UI", 9),
            justify=tk.CENTER,
        )
        desc_label.pack(pady=(10, 15))

        # 关闭按钮
        close_btn = ttk.Button(main_frame, text="关闭", command=self.destroy)
        close_btn.pack()