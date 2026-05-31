#include "file_operations.h"
#include <windows.h>
#include <shlwapi.h>
#include <sstream>
#include <iostream>

#pragma comment(lib, "shlwapi.lib")

std::vector<FileInfo> FileOperations::get_all_files(const std::string& directory) {
    std::vector<FileInfo> files;
    std::string search_path = directory + "\\*";
    
    WIN32_FIND_DATAA find_data;
    HANDLE hFind = FindFirstFileA(search_path.c_str(), &find_data);
    
    if (hFind == INVALID_HANDLE_VALUE) {
        return files;
    }
    
    do {
        if (strcmp(find_data.cFileName, ".") == 0 || strcmp(find_data.cFileName, "..") == 0) {
            continue;
        }
        
        std::string full_path = directory + "\\" + find_data.cFileName;
        
        if (find_data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
            // 递归处理子目录
            std::vector<FileInfo> sub_files = get_all_files(full_path);
            files.insert(files.end(), sub_files.begin(), sub_files.end());
        } else {
            // 添加文件信息
            FileInfo info;
            info.path = full_path;
            info.creation_time = get_creation_time(full_path);
            files.push_back(info);
        }
    } while (FindNextFileA(hFind, &find_data));
    
    FindClose(hFind);
    return files;
}

bool FileOperations::move_file(const std::string& source, const std::string& destination) {
    // 检查目标文件是否存在
    if (PathFileExistsA(destination.c_str())) {
        // 处理重名
        std::string dir = PathRemoveFileSpecA(destination.c_str());
        std::string filename = PathFindFileNameA(destination.c_str());
        std::string name, ext;
        
        size_t dot_pos = filename.find_last_of('.');
        if (dot_pos != std::string::npos) {
            name = filename.substr(0, dot_pos);
            ext = filename.substr(dot_pos);
        } else {
            name = filename;
            ext = "";
        }
        
        int counter = 1;
        std::string new_destination;
        do {
            std::stringstream ss;
            ss << dir << "\\" << name << "(" << counter << ")" << ext;
            new_destination = ss.str();
            counter++;
        } while (PathFileExistsA(new_destination.c_str()));
        
        return MoveFileA(source.c_str(), new_destination.c_str()) != FALSE;
    }
    
    return MoveFileA(source.c_str(), destination.c_str()) != FALSE;
}

bool FileOperations::delete_empty_folders(const std::string& directory) {
    std::string search_path = directory + "\\*";
    
    WIN32_FIND_DATAA find_data;
    HANDLE hFind = FindFirstFileA(search_path.c_str(), &find_data);
    
    if (hFind == INVALID_HANDLE_VALUE) {
        return false;
    }
    
    std::vector<std::string> subdirs;
    
    do {
        if (strcmp(find_data.cFileName, ".") == 0 || strcmp(find_data.cFileName, "..") == 0) {
            continue;
        }
        
        std::string full_path = directory + "\\" + find_data.cFileName;
        
        if (find_data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
            subdirs.push_back(full_path);
        }
    } while (FindNextFileA(hFind, &find_data));
    
    FindClose(hFind);
    
    // 递归删除子目录
    for (const std::string& subdir : subdirs) {
        delete_empty_folders(subdir);
    }
    
    // 检查当前目录是否为空
    hFind = FindFirstFileA(search_path.c_str(), &find_data);
    if (hFind == INVALID_HANDLE_VALUE) {
        return false;
    }
    
    bool is_empty = true;
    do {
        if (strcmp(find_data.cFileName, ".") != 0 && strcmp(find_data.cFileName, "..") != 0) {
            is_empty = false;
            break;
        }
    } while (FindNextFileA(hFind, &find_data));
    
    FindClose(hFind);
    
    if (is_empty) {
        return RemoveDirectoryA(directory.c_str()) != FALSE;
    }
    
    return true;
}

std::time_t FileOperations::get_creation_time(const std::string& file_path) {
    WIN32_FILE_ATTRIBUTE_DATA file_info;
    if (!GetFileAttributesExA(file_path.c_str(), GetFileExInfoStandard, &file_info)) {
        return 0;
    }
    
    // 将FILETIME转换为time_t
    ULARGE_INTEGER uli;
    uli.LowPart = file_info.ftCreationTime.dwLowDateTime;
    uli.HighPart = file_info.ftCreationTime.dwHighDateTime;
    
    // Windows FILETIME是从1601年1月1日开始的100纳秒数
    // 转换为从1970年1月1日开始的秒数
    const ULONGLONG epoch_diff = 116444736000000000ULL;
    return static_cast<std::time_t>((uli.QuadPart - epoch_diff) / 10000000);
}