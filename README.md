# KunOrder - Windows 文件整理工具

一款轻量高效的 Windows 文件整理工具，零运行时外部依赖，打包后开箱即用。

## ✨ 功能特性

### 模式一：手动递归整理（日期模式）
- 选择一个文件夹，递归扫描其中所有文件
- 将所有文件提升到受控父文件夹根目录，删除空的子文件夹
- 按文件的创建日期，在同一天创建的文件归入 `年-月-日` 格式的子文件夹
- 支持排除指定扩展名的文件

### 模式二：自动监控整理（格式模式）
- 在设置中指定要监控的文件夹
- 开启监控后，自动检测文件夹一级目录下的新文件
- 按文件扩展名自动分类到对应文件夹（如"图片文件"、"文档文件"等）
- **不递归**，仅监控一级目录

### 通用功能
- 系统托盘：最小化到状态栏，双击图标恢复窗口
- 右键菜单集成：在文件夹右键菜单中添加"用 KunOrder 整理"
- 开机自启：可选开机自动启动并最小化到状态栏
- 工作状态日志：实时显示软件工作状态

## 🏗️ 技术架构

| 功能 | 技术方案 | 外部依赖 |
|------|---------|---------|
| GUI 框架 | tkinter (Python 内置) | ❌ 无 |
| 目录监控 | ctypes + ReadDirectoryChangesW | ❌ 无 |
| 系统托盘 | ctypes + Shell_NotifyIcon | ❌ 无 |
| 配置管理 | json (Python 内置) | ❌ 无 |
| 日志系统 | logging (Python 内置) | ❌ 无 |
| 文件操作 | os / shutil (Python 内置) | ❌ 无 |

**运行时外部依赖：0** — 全部使用 Python 标准库和 Windows 内置 API

## 📦 打包后体积

| 项目 | 大小 |
|------|------|
| 单文件 exe | ~12-18 MB |
| Inno Setup 安装包 | ~8-12 MB |

## 📁 项目结构

```
KunOrder/
├── build.py                      # 构建脚本
├── requirements.txt              # 开发依赖（仅 pyinstaller）
├── config/
│   └── default_config.json       # 默认配置
├── src/
│   ├── main.py                   # 程序入口
│   ├── core/
│   │   ├── config_manager.py     # 配置管理
│   │   ├── manual_organizer.py   # 手动递归整理（日期模式）
│   │   └── auto_organizer.py     # 自动监控整理（格式模式）
│   ├── gui/
│   │   ├── main_window.py        # 主窗口
│   │   ├── settings_dialog.py    # 设置对话框
│   │   └── about_dialog.py       # 关于对话框
│   └── utils/
│       ├── helpers.py            # 工具函数
│       ├── logger.py             # 日志模块
│       ├── tray_icon.py          # 系统托盘（ctypes Win32 API）
│       └── win32_monitor.py      # 目录监控（ctypes Win32 API）
├── installer/
│   └── setup.iss                 # Inno Setup 安装脚本
└── resources/
    └── icon.ico                  # 应用图标
```

## 🔧 开发

### 环境要求
- Python 3.8+
- Windows 10/11

### 运行
```bash
cd src
python main.py
```

### 构建 exe
```bash
pip install pyinstaller
python build.py
```

构建选项：
- `python build.py` — 发行版构建
- `python build.py --debug` — 调试版（显示控制台）
- `python build.py --clean` — 清理后重新构建

### 制作安装包
1. 先执行 `python build.py` 生成 `dist/KunOrder.exe`
2. 使用 [Inno Setup](https://jrsoftware.org/isinfo.php) 编译 `installer/setup.iss`
3. 生成的安装包位于 `dist/KunOrderSetup.exe`

## 📝 命令行参数

| 参数 | 说明 |
|------|------|
| `--manual <路径>` | 启动时立即整理指定文件夹 |
| `--minimized` | 启动时最小化到状态栏 |

## 📄 许可证

MIT License