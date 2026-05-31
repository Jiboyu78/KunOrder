cmake_minimum_required(VERSION 3.18)
project(file_organizer_cpp)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# 查找Python和pybind11
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)
execute_process(
    COMMAND ${Python3_EXECUTABLE} -m pybind11 --cmakedir
    OUTPUT_VARIABLE PYBIND11_CMAKE_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
list(APPEND CMAKE_PREFIX_PATH ${PYBIND11_CMAKE_DIR})
find_package(pybind11 REQUIRED)

# 添加Python扩展模块
pybind11_add_module(file_organizer_cpp
    src/cpp/file_operations.cpp
    src/cpp/directory_monitor.cpp
    src/cpp/wrapper.cpp
)

# 设置输出目录
set_target_properties(file_organizer_cpp PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY ${CMAKE_SOURCE_DIR}/src/cpp
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_SOURCE_DIR}/src/cpp
)

# Windows特定设置
if(WIN32)
    target_compile_definitions(file_organizer_cpp PRIVATE WIN32_LEAN_AND_MEAN NOMINMAX)
    target_link_libraries(file_organizer_cpp PRIVATE shlwapi)
endif()