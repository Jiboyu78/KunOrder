"""
Windows 目录监控模块 - 使用 ctypes 调用 Win32 ReadDirectoryChangesW API
零外部依赖，替代 watchdog 和 C++ 模块
"""

import ctypes
import ctypes.wintypes
import os
import threading
import time

# Windows 常量
FILE_LIST_DIRECTORY = 0x00000001
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
FILE_SHARE_DELETE = 0x00000004
OPEN_EXISTING = 3
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
FILE_FLAG_OVERLAPPED = 0x40000000
FILE_NOTIFY_CHANGE_FILE_NAME = 0x00000001
FILE_NOTIFY_CHANGE_DIR_NAME = 0x00000002
FILE_NOTIFY_CHANGE_SIZE = 0x00000008
FILE_NOTIFY_CHANGE_LAST_WRITE = 0x00000010

FILE_ACTION_ADDED = 0x00000001
FILE_ACTION_REMOVED = 0x00000002
FILE_ACTION_MODIFIED = 0x00000003
FILE_ACTION_RENAMED_OLD_NAME = 0x00000004
FILE_ACTION_RENAMED_NEW_NAME = 0x00000005

INFINITE = 0xFFFFFFFF
WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT = 0x00000102

# Windows API 类型
HANDLE = ctypes.wintypes.HANDLE
DWORD = ctypes.wintypes.DWORD
BOOL = ctypes.wintypes.BOOL
LPCSTR = ctypes.c_char_p
LPCVOID = ctypes.c_void_p
LPVOID = ctypes.c_void_p

# 结构体定义
class OVERLAPPED(ctypes.Structure):
    _fields_ = [
        ("Internal", LPVOID),
        ("InternalHigh", LPVOID),
        ("Offset", DWORD),
        ("OffsetHigh", DWORD),
        ("hEvent", HANDLE),
    ]

class FILE_NOTIFY_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("NextEntryOffset", DWORD),
        ("Action", DWORD),
        ("FileNameLength", DWORD),
        ("FileName", ctypes.c_wchar * 1),  # 变长，仅占位
    ]

# 加载 Windows API
kernel32 = ctypes.windll.kernel32
CreateFileW = kernel32.CreateFileW
CreateFileW.restype = HANDLE
CreateFileW.argtypes = [ctypes.c_wchar_p, DWORD, DWORD, LPVOID, DWORD, DWORD, HANDLE]

ReadDirectoryChangesW = kernel32.ReadDirectoryChangesW
ReadDirectoryChangesW.restype = BOOL
ReadDirectoryChangesW.argtypes = [HANDLE, LPVOID, DWORD, BOOL, DWORD, LPVOID, ctypes.POINTER(OVERLAPPED), LPVOID]

CreateEventW = kernel32.CreateEventW
CreateEventW.restype = HANDLE
CreateEventW.argtypes = [LPVOID, BOOL, BOOL, ctypes.c_wchar_p]

SetEvent = kernel32.SetEvent
SetEvent.restype = BOOL
SetEvent.argtypes = [HANDLE]

ResetEvent = kernel32.ResetEvent
ResetEvent.restype = BOOL
ResetEvent.argtypes = [HANDLE]

WaitForMultipleObjects = kernel32.WaitForMultipleObjects
WaitForMultipleObjects.restype = DWORD
WaitForMultipleObjects.argtypes = [DWORD, ctypes.POINTER(HANDLE), BOOL, DWORD]

GetOverlappedResult = kernel32.GetOverlappedResult
GetOverlappedResult.restype = BOOL
GetOverlappedResult.argtypes = [HANDLE, ctypes.POINTER(OVERLAPPED), ctypes.POINTER(DWORD), BOOL]

CloseHandle = kernel32.CloseHandle
CloseHandle.restype = BOOL
CloseHandle.argtypes = [HANDLE]


class DirectoryMonitor:
    """
    使用 Win32 API ReadDirectoryChangesW 监控目录变化
    在独立线程中运行，检测到新文件时通过回调通知
    """

    def __init__(self):
        self._watch_directories = []
        self._running = False
        self._stop_event = None
        self._thread = None
        self._callback = None
        self._dir_handles = []

    def add_watch(self, directory):
        """添加要监控的目录"""
        if os.path.isdir(directory) and directory not in self._watch_directories:
            self._watch_directories.append(directory)
            return True
        return False

    def remove_watch(self, directory):
        """移除监控的目录"""
        try:
            self._watch_directories.remove(directory)
            return True
        except ValueError:
            return False

    def start(self, callback):
        """
        启动目录监控

        Args:
            callback: 回调函数，接收文件路径字符串作为参数
        """
        if self._running:
            return

        if not self._watch_directories:
            return

        self._callback = callback
        self._running = True
        self._stop_event = CreateEventW(None, True, False, None)
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """停止目录监控"""
        if not self._running:
            return

        self._running = False
        if self._stop_event:
            SetEvent(self._stop_event)

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

        # 关闭目录句柄
        for handle in self._dir_handles:
            try:
                CloseHandle(handle)
            except Exception:
                pass
        self._dir_handles = []

        # 关闭停止事件句柄
        if self._stop_event:
            try:
                CloseHandle(self._stop_event)
            except Exception:
                pass
            self._stop_event = None

    def is_running(self):
        """返回监控是否正在运行"""
        return self._running

    def _monitor_loop(self):
        """监控线程主循环"""
        buffer_size = 4096

        while self._running:
            event_handles = []
            overlapped_list = []
            self._dir_handles = []

            # 添加停止事件（始终是第一个）
            event_handles.append(self._stop_event)

            # 为每个目录创建监控
            for directory in self._watch_directories:
                dir_handle = CreateFileW(
                    directory,
                    FILE_LIST_DIRECTORY,
                    FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                    None,
                    OPEN_EXISTING,
                    FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED,
                    None,
                )

                if dir_handle == HANDLE(-1).value or not dir_handle:
                    continue

                self._dir_handles.append(dir_handle)

                event_handle = CreateEventW(None, True, False, None)
                event_handles.append(event_handle)

                overlapped = OVERLAPPED()
                overlapped.hEvent = event_handle
                overlapped_list.append(overlapped)

                # 分配缓冲区
                buffer = ctypes.create_string_buffer(buffer_size)

                # 开始异步监控（不递归）
                ReadDirectoryChangesW(
                    dir_handle,
                    buffer,
                    buffer_size,
                    False,  # 不递归
                    FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_SIZE | FILE_NOTIFY_CHANGE_LAST_WRITE,
                    None,
                    ctypes.byref(overlapped),
                    None,
                )

            if len(event_handles) <= 1:
                # 没有成功打开的目录
                time.sleep(1)
                continue

            # 等待事件
            handles_array = (HANDLE * len(event_handles))(*event_handles)
            wait_result = WaitForMultipleObjects(
                len(event_handles),
                handles_array,
                False,
                5000,  # 5秒超时，避免死锁
            )

            if wait_result == WAIT_OBJECT_0:
                # 停止事件触发
                break
            elif wait_result == WAIT_TIMEOUT:
                # 超时，清理本轮资源后重新开始
                self._cleanup_event_handles(event_handles, 1)
                continue
            elif WAIT_OBJECT_0 < wait_result < WAIT_OBJECT_0 + len(event_handles):
                # 某个目录有变化
                index = wait_result - WAIT_OBJECT_0 - 1

                if 0 <= index < len(self._dir_handles):
                    bytes_returned = DWORD()
                    if GetOverlappedResult(
                        self._dir_handles[index],
                        ctypes.byref(overlapped_list[index]),
                        ctypes.byref(bytes_returned),
                        False,
                    ):
                        # 解析通知信息
                        self._process_notifications(
                            buffer,
                            bytes_returned.value,
                            self._watch_directories[index] if index < len(self._watch_directories) else "",
                        )

                # 清理本轮资源
                self._cleanup_event_handles(event_handles, 1)
            else:
                # 未知错误，清理后继续
                self._cleanup_event_handles(event_handles, 1)
                time.sleep(0.1)

        # 最终清理
        for handle in self._dir_handles:
            try:
                CloseHandle(handle)
            except Exception:
                pass
        self._dir_handles = []

    def _process_notifications(self, buffer, bytes_returned, watch_directory):
        """处理文件变更通知"""
        if bytes_returned == 0:
            return

        offset = 0
        while offset < bytes_returned:
            notify = ctypes.cast(
                ctypes.byref(buffer, offset),
                ctypes.POINTER(FILE_NOTIFY_INFORMATION),
            ).contents

            if notify.Action in (FILE_ACTION_ADDED, FILE_ACTION_RENAMED_NEW_NAME):
                # 提取文件名（变长 Unicode 字符串）
                filename_length = notify.FileNameLength
                filename_bytes = ctypes.string_at(
                    ctypes.byref(notify.FileName),
                    filename_length,
                )
                try:
                    filename = filename_bytes.decode("utf-16-le")
                except UnicodeDecodeError:
                    filename = ""

                if filename and self._callback:
                    full_path = os.path.join(watch_directory, filename)
                    # 在新线程中调用回调，避免阻塞监控线程
                    threading.Thread(
                        target=self._callback,
                        args=(full_path,),
                        daemon=True,
                    ).start()

            # 移动到下一个通知
            if notify.NextEntryOffset == 0:
                break
            offset += notify.NextEntryOffset

    def _cleanup_event_handles(self, event_handles, start_index):
        """清理事件句柄"""
        for i in range(start_index, len(event_handles)):
            try:
                CloseHandle(event_handles[i])
            except Exception:
                pass