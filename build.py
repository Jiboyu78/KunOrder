"""
KunOrder 构建脚本
使用 PyInstaller 将应用打包为单个 exe 文件

用法:
    python build.py              # 构建发行版
    python build.py --debug      # 构建调试版（显示控制台）
    python build.py --clean      # 清理构建文件后重新构建
"""

import os
import sys
import shutil
import subprocess


def clean_build():
    """清理构建文件"""
    dirs_to_clean = ["build", "dist"]
    for d in dirs_to_clean:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"已清理: {d}/")

    # 清理 spec 文件
    spec_file = "KunOrder.spec"
    if os.path.exists(spec_file):
        os.remove(spec_file)
        print(f"已清理: {spec_file}")


def build(debug=False):
    """使用 PyInstaller 构建"""
    # 确保在项目根目录
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)

    # src 目录路径
    src_dir = os.path.join(project_root, "src")

    # PyInstaller 命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=KunOrder",
        "--onefile",
        "--noconfirm",
        # 添加 src 目录到路径
        f"--paths={src_dir}",
    ]

    if not debug:
        cmd.append("--windowed")  # 不显示控制台
    else:
        cmd.append("--console")   # 显示控制台（调试用）

    # 添加资源文件
    icon_path = os.path.join("resources", "icon.ico")
    if os.path.exists(icon_path):
        cmd.append(f"--icon={icon_path}")

    # 添加数据文件 - 配置文件
    config_dir = os.path.join("config", "default_config.json")
    if os.path.exists(config_dir):
        cmd.append(f"--add-data={config_dir};config")

    resources_dir = os.path.join("resources")
    if os.path.exists(resources_dir) and os.listdir(resources_dir):
        cmd.append(f"--add-data={resources_dir};resources")

    # 隐式导入（确保 PyInstaller 能找到这些模块）
    hidden_imports = [
        # tkinter 相关
        "tkinter",
        "tkinter.ttk",
        "tkinter.filedialog",
        "tkinter.messagebox",
        "tkinter.scrolledtext",
        # 项目模块
        "gui.main_window",
        "gui.settings_dialog",
        "gui.about_dialog",
        "core.manual_organizer",
        "core.auto_organizer",
        "core.config_manager",
        "utils.helpers",
        "utils.logger",
        "utils.tray_icon",
        "utils.win32_monitor",
    ]
    for imp in hidden_imports:
        cmd.append(f"--hidden-import={imp}")

    # 排除不需要的模块以减小体积
    excludes = [
        "PyQt6", "PyQt5", "PySide6", "PySide2",
        "matplotlib", "numpy", "pandas", "scipy",
        "PIL", "watchdog", "pybind11",
        "unittest", "xml", "html",
        "email", "http", "urllib",
        "logging.handlers",
    ]
    for exc in excludes:
        cmd.append(f"--exclude-module={exc}")

    # 入口文件
    cmd.append(os.path.join("src", "main.py"))

    print("=" * 60)
    print("KunOrder 构建开始")
    print(f"模式: {'调试' if debug else '发行'}")
    print(f"命令: {' '.join(cmd)}")
    print("=" * 60)

    result = subprocess.run(cmd, cwd=project_root)

    if result.returncode == 0:
        print("\n" + "=" * 60)
        print("✅ 构建成功!")
        exe_path = os.path.join("dist", "KunOrder.exe")
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"输出文件: {exe_path}")
            print(f"文件大小: {size_mb:.1f} MB")
        print("=" * 60)
    else:
        print("\n❌ 构建失败!")
        sys.exit(1)


def main():
    debug = "--debug" in sys.argv
    clean = "--clean" in sys.argv

    if clean:
        clean_build()

    build(debug=debug)


if __name__ == "__main__":
    main()