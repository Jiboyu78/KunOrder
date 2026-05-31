#ifndef DIRECTORY_MONITOR_H
#define DIRECTORY_MONITOR_H

#include <string>
#include <vector>
#include <thread>
#include <functional>
#include <windows.h>

class DirectoryMonitor {
public:
    DirectoryMonitor();
    ~DirectoryMonitor();
    
    // 添加要监控的目录
    bool add_watch(const std::string& directory);
    
    // 移除监控的目录
    bool remove_watch(const std::string& directory);
    
    // 开始监控
    void start(std::function<void(const std::string&)> callback);
    
    // 停止监控
    void stop();
    
    // 检查是否正在运行
    bool is_running() const { return running; }

private:
    void monitor_thread();
    
    std::vector<std::string> watch_directories;
    std::vector<HANDLE> directory_handles;
    std::thread monitor_thread_handle;
    std::function<void(const std::string&)> file_callback;
    bool running;
    HANDLE stop_event;
};

#endif // DIRECTORY_MONITOR_H