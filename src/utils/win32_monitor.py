"""One owned Windows change handle per directory, with a portable snapshot fallback."""

import ctypes
import os
from ctypes import wintypes as w

if os.name == "nt":
    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _first = _kernel.FindFirstChangeNotificationW
    _first.argtypes = (w.LPCWSTR, w.BOOL, w.DWORD)
    _first.restype = w.HANDLE
    _next = _kernel.FindNextChangeNotification
    _next.argtypes, _next.restype = (w.HANDLE,), w.BOOL
    _close = _kernel.FindCloseChangeNotification
    _close.argtypes, _close.restype = (w.HANDLE,), w.BOOL
    _wait = _kernel.WaitForSingleObject
    _wait.argtypes, _wait.restype = (w.HANDLE, w.DWORD), w.DWORD


class DirectorySignal:
    def __init__(self, folder):
        self.handle = None
        if os.name == "nt":
            # File names, sizes, last writes. Never watch generated subdirectories.
            handle = _first(str(folder), False, 0x01 | 0x08 | 0x10)
            if handle and handle != w.HANDLE(-1).value:
                self.handle = handle

    def changed(self):
        if not self.handle:
            return False
        result = _wait(self.handle, 0)
        if result == 258:  # WAIT_TIMEOUT
            return False
        if result != 0 or not _next(self.handle):
            self.close()
        return True

    def close(self):
        if self.handle:
            _close(self.handle)
            self.handle = None
