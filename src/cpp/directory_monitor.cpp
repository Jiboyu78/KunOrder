#include "directory_monitor.h"
#include <iostream>

DirectoryMonitor::DirectoryMonitor() : running(false), stop_event(NULL) {
    stop_event = CreateEvent(NULL, TRUE, FALSE, NULL);
}

DirectoryMonitor::~DirectoryMonitor() {
    stop();
    CloseHandle(stop_event);
}

bool DirectoryMonitor::add_watch(const std::string& directory) {
    // 检查目录是否存在
    DWORD attrs = GetFileAttributesA(directory.c_str());
    if (attrs == INVALID_FILE_ATTRIBUTES || !(attrs & FILE_ATTRIBUTE_DIRECTORY)) {
        return false;
    }
    
    watch_directories.push_back(directory);
    return true;
}

bool DirectoryMonitor::remove_watch(const std::string& directory) {
    auto it = std::find(watch_directories.begin(), watch_directories.end(), directory);
    if (it != watch_directories.end()) {
        watch_directories.erase(it);
        return true;
    }
    return false;
}

void DirectoryMonitor::start(std::function<void(const std::string&)> callback) {
    if (running) {
        return;
    }
    
    file_callback = callback;
    running = true;
    ResetEvent(stop_event);
    monitor_thread_handle = std::thread(&DirectoryMonitor::monitor_thread, this);
}

void DirectoryMonitor::stop() {
    if (!running) {
        return;
    }
    
    running = false;
    SetEvent(stop_event);
    
    if (monitor_thread_handle.joinable()) {
        monitor_thread_handle.join();
    }
    
    // 关闭所有目录句柄
    for (HANDLE handle : directory_handles) {
        CloseHandle(handle);
    }
    directory_handles.clear();
}

void DirectoryMonitor::monitor_thread() {
    const int buffer_size = 4096;
    char buffer[buffer_size];
    
    while (running) {
        directory_handles.clear();
        std::vector<OVERLAPPED> overlapped_list;
        std::vector<HANDLE> event_handles;
        
        // 添加停止事件
        event_handles.push_back(stop_event);
        
        // 为每个目录创建监控句柄
        for (const std::string& dir : watch_directories) {
            HANDLE dir_handle = CreateFileA(
                dir.c_str(),
                FILE_LIST_DIRECTORY,
                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                NULL,
                OPEN_EXISTING,
                FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED,
                NULL
            );
            
            if (dir_handle == INVALID_HANDLE_VALUE) {
                continue;
            }
            
            directory_handles.push_back(dir_handle);
            
            HANDLE event_handle = CreateEvent(NULL, TRUE, FALSE, NULL);
            event_handles.push_back(event_handle);
            
            OVERLAPPED overlapped = {0};
            overlapped.hEvent = event_handle;
            overlapped_list.push_back(overlapped);
            
            // 开始异步监控
            ReadDirectoryChangesW(
                dir_handle,
                buffer,
                buffer_size,
                FALSE, // 不递归监控
                FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_SIZE | FILE_NOTIFY_CHANGE_LAST_WRITE,
                NULL,
                &overlapped,
                NULL
            );
        }
        
        // 等待事件
        DWORD wait_result = WaitForMultipleObjects(
            event_handles.size(),
            event_handles.data(),
            FALSE,
            INFINITE
        );
        
        if (wait_result == WAIT_OBJECT_0) {
            // 停止事件
            break;
        } else if (wait_result > WAIT_OBJECT_0 && wait_result < WAIT_OBJECT_0 + event_handles.size()) {
            int index = wait_result - WAIT_OBJECT_0 - 1;
            
            if (index >= 0 && index < directory_handles.size()) {
                DWORD bytes_returned;
                if (GetOverlappedResult(directory_handles[index], &overlapped_list[index], &bytes_returned, FALSE)) {
                    PFILE_NOTIFY_INFORMATION pNotify = (PFILE_NOTIFY_INFORMATION)buffer;
                    
                    do {
                        if (pNotify->Action == FILE_ACTION_ADDED || pNotify->Action == FILE_ACTION_RENAMED_NEW_NAME) {
                            // 转换文件名
                            char filename[MAX_PATH];
                            WideCharToMultiByte(CP_ACP, 0, pNotify->FileName, pNotify->FileNameLength / 2, filename, MAX_PATH, NULL, NULL);
                            filename[pNotify->FileNameLength / 2] = '\0';
                            
                            std::string full_path = watch_directories[index] + "\\" + filename;
                            
                            // 调用回调函数
                            if (file_callback) {
                                file_callback(full_path);
                            }
                        }
                        
                        if (pNotify->NextEntryOffset == 0) {
                            break;
                        }
                        
                        pNotify = (PFILE_NOTIFY_INFORMATION)((char*)pNotify + pNotify->NextEntryOffset);
                    } while (true);
                }
            }
        }
        
        // 关闭事件句柄
        for (size_t i = 1; i < event_handles.size(); i++) {
            CloseHandle(event_handles[i]);
        }
    }
}