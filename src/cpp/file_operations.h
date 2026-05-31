#ifndef FILE_OPERATIONS_H
#define FILE_OPERATIONS_H

#include <string>
#include <vector>
#include <ctime>

struct FileInfo {
    std::string path;
    std::time_t creation_time;
};

class FileOperations {
public:
    // 递归获取目录下的所有文件
    static std::vector<FileInfo> get_all_files(const std::string& directory);
    
    // 移动文件，处理重名
    static bool move_file(const std::string& source, const std::string& destination);
    
    // 删除空文件夹
    static bool delete_empty_folders(const std::string& directory);
    
    // 获取文件创建时间
    static std::time_t get_creation_time(const std::string& file_path);
};

#endif // FILE_OPERATIONS_H