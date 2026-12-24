"""Windows notification icon. The hidden window shares Tk's native message pump.

Only queue plain strings inside the window procedure. Tk dispatch, including
shutdown, always happens outside the native callback on the GUI thread.
"""

import ctypes as c
import logging
import os
from ctypes import wintypes as w

log = logging.getLogger(__name__)
CLASS_NAME = "KunOrder.NotificationWindow.1"
WM_TRAY = 0x8001
WM_SHOW = 0x8002
WM_CLOSE = 0x0010
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
WNDPROC = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT),
        ("proc", WNDPROC),
        ("classExtra", c.c_int),
        ("windowExtra", c.c_int),
        ("instance", w.HINSTANCE),
        ("icon", w.HICON),
        ("cursor", w.HANDLE),
        ("background", w.HBRUSH),
        ("menu", w.LPCWSTR),
        ("name", w.LPCWSTR),
    ]


class NotifyData(c.Structure):
    _fields_ = [
        ("cbSize", w.DWORD),
        ("hWnd", w.HWND),
        ("uID", w.UINT),
        ("uFlags", w.UINT),
        ("uCallbackMessage", w.UINT),
        ("hIcon", w.HICON),
        ("szTip", w.WCHAR * 128),
        ("dwState", w.DWORD),
        ("dwStateMask", w.DWORD),
        ("szInfo", w.WCHAR * 256),
        ("uVersion", w.UINT),
        ("szInfoTitle", w.WCHAR * 64),
        ("dwInfoFlags", w.DWORD),
        ("guidItem", c.c_ubyte * 16),
        ("hBalloonIcon", w.HICON),
    ]


def _api(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.argtypes, fn.restype = args, result
    return fn


_user = c.WinDLL("user32", use_last_error=True)
_module = _api(c.WinDLL("kernel32"), "GetModuleHandleW", w.HINSTANCE, w.LPCWSTR)
_notify = _api(c.WinDLL("shell32"), "Shell_NotifyIconW", w.BOOL, w.DWORD, c.POINTER(NotifyData))
_register = _api(_user, "RegisterClassW", w.ATOM, c.POINTER(WindowClass))
_unregister = _api(_user, "UnregisterClassW", w.BOOL, w.LPCWSTR, w.HINSTANCE)
_message = _api(_user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)
_find = _api(_user, "FindWindowW", w.HWND, w.LPCWSTR, w.LPCWSTR)
_create = _api(
    _user,
    "CreateWindowExW",
    w.HWND,
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    w.HWND,
    w.HMENU,
    w.HINSTANCE,
    w.LPVOID,
)
_destroy = _api(_user, "DestroyWindow", w.BOOL, w.HWND)
_default = _api(_user, "DefWindowProcW", c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_post = _api(_user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
_load = _api(_user, "LoadImageW", w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, c.c_int, c.c_int, w.UINT)
_free = _api(_user, "DestroyIcon", w.BOOL, w.HICON)
_menu = _api(_user, "CreatePopupMenu", w.HMENU)
_append = _api(_user, "AppendMenuW", w.BOOL, w.HMENU, w.UINT, c.c_size_t, w.LPCWSTR)
_track = _api(_user, "TrackPopupMenu", w.UINT, w.HMENU, w.UINT, c.c_int, c.c_int, c.c_int, w.HWND, w.LPVOID)
_dispose = _api(_user, "DestroyMenu", w.BOOL, w.HMENU)
_cursor = _api(_user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
_foreground = _api(_user, "SetForegroundWindow", w.BOOL, w.HWND)


def show_existing():
    hwnd = _find(CLASS_NAME, "KunOrder")
    return bool(hwnd and _post(hwnd, WM_SHOW, 0, 0))


class TrayIcon:
    def __init__(self, dispatch, icon):
        self.dispatch = dispatch
        self.visible = False
        self.recreated = _message("TaskbarCreated")
        self._callback = WNDPROC(self._proc)
        self.instance = _module(None)
        self.data = NotifyData()
        wc = WindowClass(proc=self._callback, instance=self.instance, name=CLASS_NAME)
        if not _register(c.byref(wc)):
            raise c.WinError(c.get_last_error())
        try:
            data = self.data
            data.cbSize = c.sizeof(data)
            data.uID = 1
            data.uCallbackMessage = WM_TRAY
            data.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
            data.szTip = "KunOrder · 点击恢复窗口"
            data.hWnd = _create(0, CLASS_NAME, "KunOrder", 0, 0, 0, 0, 0, None, None, self.instance, None)
            if not data.hWnd:
                raise c.WinError(c.get_last_error())
            data.hIcon = _load(None, os.fspath(icon), 1, 0, 0, 0x0010 | 0x0040)
            if not data.hIcon:
                raise c.WinError(c.get_last_error())
            self.ensure()
        except BaseException:
            self.close()
            raise

    def ensure(self):
        """An icon is a recovery path only after the shell confirms it exists."""
        if not self.data.hWnd:
            return False
        if self.visible and _notify(NIM_MODIFY, c.byref(self.data)):
            return True
        self.visible = bool(_notify(NIM_ADD, c.byref(self.data)))
        return self.visible

    def close(self):
        data = self.data
        if data.hWnd:
            _notify(NIM_DELETE, c.byref(data))
            _destroy(data.hWnd)
            data.hWnd = None
        if data.hIcon:
            _free(data.hIcon)
            data.hIcon = None
        if self.instance:
            _unregister(CLASS_NAME, self.instance)
            self.instance = None
        self.visible = False

    def _proc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_SHOW:
                self.dispatch("show")
            elif msg == WM_TRAY:
                if lparam in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    self.dispatch("show")
                elif lparam == WM_RBUTTONUP:
                    self._popup(hwnd)
            elif self.recreated and msg == self.recreated:
                self.dispatch("refresh")
            elif msg != WM_CLOSE:
                return _default(hwnd, msg, wparam, lparam)
        except Exception:
            log.exception("Tray callback")
        return 0

    def _popup(self, hwnd):
        menu = _menu()
        if not menu:
            return
        try:
            _append(menu, 0, 1, "打开 KunOrder")
            _append(menu, 0x0800, 0, None)
            _append(menu, 0, 2, "退出应用")
            point = w.POINT()
            if _cursor(c.byref(point)):
                _foreground(hwnd)
                # TPM_RETURNCMD | TPM_RIGHTBUTTON
                choice = _track(menu, 0x0102, point.x, point.y, 0, hwnd, None)
                _post(hwnd, 0, 0, 0)
                if choice in (1, 2):
                    self.dispatch("show" if choice == 1 else "quit")
        finally:
            _dispose(menu)
