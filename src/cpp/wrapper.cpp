#include <pybind11/pybind11.h>
#include <pybind11/functional.h>
#include "file_operations.h"
#include "directory_monitor.h"

namespace py = pybind11;

PYBIND11_MODULE(file_organizer_cpp, m) {
    m.doc() = "File Organizer C++高性能模块";
    
    // FileInfo结构体
    py::class_<FileInfo>(m, "FileInfo")
        .def_readwrite("path", &FileInfo::path)
        .def_readwrite("creation_time", &FileInfo::creation_time);
    
    // FileOperations类
    py::class_<FileOperations>(m, "FileOperations")
        .def_static("get_all_files", &FileOperations::get_all_files)
        .def_static("move_file", &FileOperations::move_file)
        .def_static("delete_empty_folders", &FileOperations::delete_empty_folders)
        .def_static("get_creation_time", &FileOperations::get_creation_time);
    
    // DirectoryMonitor类
    py::class_<DirectoryMonitor>(m, "DirectoryMonitor")
        .def(py::init<>())
        .def("add_watch", &DirectoryMonitor::add_watch)
        .def("remove_watch", &DirectoryMonitor::remove_watch)
        .def("start", &DirectoryMonitor::start)
        .def("stop", &DirectoryMonitor::stop)
        .def("is_running", &DirectoryMonitor::is_running);
}