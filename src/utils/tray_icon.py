"""
Windows 系统托盘模块 - 使用 ctypes 调用 Shell_NotifyIcon Win32 API
零外部依赖，替代 PyQt6 QSystemTrayIcon
"""

import ctypes
import ctypes.wintypes
import os
import threading

# Windows 常量
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 1
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111
WM_LBUTTONDBLCLK = 0x0203

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

NIIF_INFO = 0x00000001
NIIF_WARNING = 0x00000002
NIIF_ERROR = 0x00000003

WS_OVERLAPPED = 0x00000000
CW_USEDEFAULT = -2147483648

# 菜单常量
MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
MF_GRAYED = 0x00000001
MF_BYPOSITION = 0x00000400
TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002

# 结构体
class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.wintypes.DWORD),
        ("hWnd", ctypes.wintypes.HWND),
        ("uID", ctypes.wintypes.UINT),
        ("uFlags", ctypes.wintypes.UINT),
        ("uCallbackMessage", ctypes.wintypes.UINT),
        ("hIcon", ctypes.wintypes.HICON),
        ("szTip", ctypes.c_wchar * 128),
        ("dwState", ctypes.wintypes.DWORD),
        ("dwStateMask", ctypes.wintypes.DWORD),
        ("szInfo", ctypes.c_wchar * 256),
        ("uVersion", ctypes.wintypes.UINT),
        ("szInfoTitle", ctypes.c_wchar * 64),
        ("dwInfoFlags", ctypes.wintypes.DWORD),
    ]

class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", ctypes.wintypes.UINT),
        ("lpfnWndProc", ctypes.c_void_p),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", ctypes.wintypes.HINSTANCE),
        ("hIcon", ctypes.wintypes.HICON),
        ("hCursor", ctypes.wintypes.HANDLE),
        ("hbrBackground", ctypes.wintypes.HBRUSH),
        ("lpszMenuName", ctypes.c_wchar_p),
        ("lpszClassName", ctypes.c_wchar_p),
    ]

class MSG(ctypes.Structure):
    _fields_ = [
        ("hWnd", ctypes.wintypes.HWND),
        ("message", ctypes.wintypes.UINT),
        ("wParam", ctypes.wintypes.WPARAM),
        ("lParam", ctypes.wintypes.LPARAM),
        ("time", ctypes.wintypes.DWORD),
        ("pt", ctypes.wintypes.POINT),
    ]

class POINT(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_long),
        ("y", ctypes.c_long),
    ]

# 加载 Windows API
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

# WNDPROC 回调类型
WNDPROC = ctypes.CFUNCTYPE(
    ctypes.c_long,
    ctypes.wintypes.HWND,
    ctypes.wintypes.UINT,
    ctypes.wintypes.WPARAM,
    ctypes.wintypes.LPARAM,
)

RegisterClassW = user32.RegisterClassW
RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
RegisterClassW.restype = ctypes.wintypes.ATOM

CreateWindowExW = user32.CreateWindowExW
CreateWindowExW.argtypes = [
    ctypes.wintypes.DWORD, ctypes.c_wchar_p, ctypes.c_wchar_p,
    ctypes.wintypes.DWORD, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.wintypes.HWND,
    ctypes.wintypes.HMENU, ctypes.wintypes.HINSTANCE, LPVOID,
]
CreateWindowExW.restype = ctypes.wintypes.HWND

DefWindowProcW = user32.DefWindowProcW
DefWindowProcW.argtypes = [
    ctypes.wintypes.HWND, ctypes.wintypes.UINT,
    ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM,
]
DefWindowProcW.restype = ctypes.c_long

GetMessageW = user32.GetMessageW
GetMessageW.argtypes = [ctypes.POINTER(MSG), ctypes.wintypes.HWND, ctypes.wintypes.UINT, ctypes.wintypes.UINT]
GetMessageW.restype = ctypes.wintypes.BOOL

TranslateMessage = user32.TranslateMessage
TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
TranslateMessage.restype = ctypes.wintypes.BOOL

DispatchMessageW = user32.DispatchMessageW
DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
DispatchMessageW.restype = ctypes.c_long

PostMessageW = user32.PostMessageW
PostMessageW.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.UINT, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM]
PostMessageW.restype = ctypes.wintypes.BOOL

PostQuitMessage = user32.PostQuitMessage
PostQuitMessage.argtypes = [ctypes.c_int]
PostQuitMessage.restype = None

DestroyWindow = user32.DestroyWindow
DestroyWindow.argtypes = [ctypes.wintypes.HWND]
DestroyWindow.restype = ctypes.wintypes.BOOL

Shell_NotifyIconW = shell32.Shell_NotifyIconW
Shell_NotifyIconW.argtypes = [ctypes.wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
Shell_NotifyIconW.restype = ctypes.wintypes.BOOL

LoadIconW = user32.LoadIconW
LoadIconW.argtypes = [ctypes.wintypes.HINSTANCE, ctypes.c_wchar_p]
LoadIconW.restype = ctypes.wintypes.HICON

LoadImageW = user32.LoadImageW
LoadImageW.argtypes = [
    ctypes.wintypes.HINSTANCE, ctypes.c_wchar_p, ctypes.wintypes.UINT,
    ctypes.c_int, ctypes.c_int, ctypes.wintypes.UINT,
]
LoadImageW.restype = ctypes.wintypes.HANDLE

CreatePopupMenu = user32.CreatePopupMenu
CreatePopupMenu.argtypes = []
CreatePopupMenu.restype = ctypes.wintypes.HMENU

AppendMenuW = user32.AppendMenuW
AppendMenuW.argtypes = [ctypes.wintypes.HMENU, ctypes.wintypes.UINT, ctypes.wintypes.UINT, ctypes.c_wchar_p]
AppendMenuW.restype = ctypes.wintypes.BOOL

TrackPopupMenu = user32.TrackPopupMenu
TrackPopupMenu.argtypes = [
    ctypes.wintypes.HMENU, ctypes.wintypes.UINT, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.wintypes.HWND, ctypes.c_void_p,
]
TrackPopupMenu.restype = ctypes.wintypes.BOOL

GetCursorPos = user32.GetCursorPos
GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
GetCursorPos.restype = ctypes.wintypes.BOOL

SetForegroundWindow = user32.SetForegroundWindow
SetForegroundWindow.argtypes = [ctypes.wintypes.HWND]
SetForegroundWindow.restype = ctypes.wintypes.BOOL

GetModuleHandleW = kernel32.GetModuleHandleW
GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
GetModuleHandleW.restype = ctypes.wintypes.HINSTANCE

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
IDI_APPLICATION = 32512


class TrayIcon:
    """
    Windows 系统托盘图标
    使用 ctypes 调用 Shell_NotifyIcon 实现

    用法:
        tray = TrayIcon()
        tray.on_show = lambda: print("显示窗口")
        tray.on_quit = lambda: print("退出")
        tray.show("提示文字", "path/to/icon.ico")
        # ...
        tray.hide()
    """

    # 自定义消息，用于从其他线程控制托盘
    WM_TRAY_SHOW = WM_USER + 100
    WM_TRAY_HIDE = WM_USER + 101
    WM_TRAY_UPDATE = WM_USER + 102
    WM_TRAY_BALLOON = WM_USER + 103

    def __init__(self):
        self._hwnd = None
        self._hicon = None
        self._thread = None
        self._running = False
        self._visible = False
        self._tip = ""
        self._nid = None

        # 回调函数（由外部设置）
        self.on_show = None       # 双击托盘图标或点击"显示"菜单
        self.on_quit = None       # 点击"退出"菜单

        # 菜单项 ID
        self._ID_SHOW = 1001
        self._ID_QUIT = 1002

        # WNDPROC 回调引用（必须保持引用，避免被 GC）
        self._wndproc = WNDPROC(self._wnd_proc)

    def show(self, tip="KunOrder", icon_path=None):
        """
        显示托盘图标（启动托盘线程）

        Args:
            tip: 鼠标悬停提示文字
            icon_path: 图标文件路径（.ico），为 None 则使用默认应用图标
        """
        if self._running:
            # 已在运行，发送更新消息
            self._tip = tip
            if self._hwnd:
                PostMessageW(self._hwnd, self.WM_TRAY_UPDATE, 0, 0)
            return

        self._tip = tip
        self._icon_path = icon_path

        self._running = True
        self._thread = threading.Thread(target=self._message_loop, daemon=True)
        self._thread.start()

    def hide(self):
        """隐藏并移除托盘图标"""
        if self._hwnd:
            PostMessageW(self._hwnd, self.WM_TRAY_HIDE, 0, 0)
        self._running = False

    def show_balloon(self, title, message, duration=3000):
        """
        显示气泡通知

        Args:
            title: 通知标题
            message: 通知内容
            duration: 显示时长（毫秒）
        """
        if self._hwnd:
            # 通过自定义消息传递参数（使用实例变量暂存）
            self._balloon_title = title
            self._balloon_message = message
            self._balloon_duration = duration
            PostMessageW(self._hwnd, self.WM_TRAY_BALLOON, 0, 0)

    def _load_icon(self, icon_path):
        """加载图标"""
        if icon_path and os.path.isfile(icon_path):
            hicon = LoadImageW(
                None,
                icon_path,
                IMAGE_ICON,
                16, 16,
                LR_LOADFROMFILE,
            )
            if hicon:
                return hicon

        # 使用默认应用图标
        return LoadIconW(None, IDI_APPLICATION)

    def _message_loop(self):
        """托盘消息循环（在独立线程中运行）"""
        # 注册窗口类
        class_name = "KunOrderTrayIcon"

        wnd_class = WNDCLASSW()
        wnd_class.lpfnWndProc = self._wndproc
        wnd_class.hInstance = GetModuleHandleW(None)
        wnd_class.lpszClassName = class_name

        atom = RegisterClassW(ctypes.byref(wnd_class))
        if atom == 0:
            # 类可能已注册
            pass

        # 创建隐藏窗口
        self._hwnd = CreateWindowExW(
            0,
            class_name,
            "KunOrder Tray",
            0,
            0, 0, 0, 0,
            None, None, GetModuleHandleW(None), None,
        )

        if not self._hwnd:
            self._running = False
            return

        # 加载图标
        self._hicon = self._load_icon(getattr(self, '_icon_path', None))

        # 创建并显示托盘图标
        self._nid = NOTIFYICONDATAW()
        self._nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        self._nid.hWnd = self._hwnd
        self._nid.uID = 1
        self._nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        self._nid.uCallbackMessage = WM_TRAYICON
        self._nid.hIcon = self._hicon
        self._nid.szTip = self._tip[:127]

        Shell_NotifyIconW(NIM_ADD, ctypes.byref(self._nid))
        self._visible = True

        # 消息循环
        msg = MSG()
        while self._running:
            ret = GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret == 0 or ret == -1:
                break
            TranslateMessage(ctypes.byref(msg))
            DispatchMessageW(ctypes.byref(msg))

        # 清理
        if self._visible and self._nid:
            Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
            self._visible = False

        if self._hwnd:
            DestroyWindow(self._hwnd)
            self._hwnd = None

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        """窗口过程"""
        if msg == WM_TRAYICON:
            # 托盘图标回调
            if lparam == WM_LBUTTONDBLCLK:
                # 双击托盘图标
                if self.on_show:
                    self.on_show()
            elif lparam == 0x0205:  # WM_RBUTTONUP
                # 右键点击 - 显示菜单
                self._show_context_menu(hwnd)
            return 0

        elif msg == WM_COMMAND:
            # 菜单命令
            cmd_id = wparam & 0xFFFF
            if cmd_id == self._ID_SHOW:
                if self.on_show:
                    self.on_show()
            elif cmd_id == self._ID_QUIT:
                if self.on_quit:
                    self.on_quit()
            return 0

        elif msg == self.WM_TRAY_SHOW:
            # 显示托盘图标
            if self._nid and not self._visible:
                Shell_NotifyIconW(NIM_ADD, ctypes.byref(self._nid))
                self._visible = True
            return 0

        elif msg == self.WM_TRAY_HIDE:
            # 隐藏托盘图标
            if self._nid and self._visible:
                Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
                self._visible = False
            # 发送退出消息循环的消息
            PostQuitMessage(0)
            return 0

        elif msg == self.WM_TRAY_UPDATE:
            # 更新托盘图标
            if self._nid:
                self._nid.szTip = self._tip[:127]
                self._nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
                Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._nid))
            return 0

        elif msg == self.WM_TRAY_BALLOON:
            # 显示气泡通知
            if self._nid:
                self._nid.uFlags = NIF_INFO
                self._nid.szInfoTitle = getattr(self, '_balloon_title', 'KunOrder')[:63]
                self._nid.szInfo = getattr(self, '_balloon_message', '')[:255]
                self._nid.dwInfoFlags = NIIF_INFO
                Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._nid))
            return 0

        elif msg == WM_DESTROY:
            PostQuitMessage(0)
            return 0

        return DefWindowProcW(hwnd, msg, wparam, lparam)

    def _show_context_menu(self, hwnd):
        """显示右键菜单"""
        menu = CreatePopupMenu()
        AppendMenuW(menu, MF_STRING, self._ID_SHOW, "显示主窗口")
        AppendMenuW(menu, MF_SEPARATOR, 0, None)
        AppendMenuW(menu, MF_STRING, self._ID_QUIT, "退出")

        # 获取鼠标位置
        pt = POINT()
        GetCursorPos(ctypes.byref(pt))

        # 必须设置前台窗口，否则菜单可能不会正确关闭
        SetForegroundWindow(hwnd)

        TrackPopupMenu(
            menu,
            TPM_LEFTALIGN | TPM_RIGHTBUTTON,
            pt.x, pt.y,
            0, hwnd, None,
        )

        PostMessageW(hwnd, 0x001F, 0, 0)  # WM_CANCELMODE = 0x001F