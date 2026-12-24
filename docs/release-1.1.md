## KunOrder 1.1 · Windows x64

**最小化后能找回窗口，整理前能看到每个文件将去哪里。**

### 下载

- [KunOrderSetup.exe](https://github.com/Jiboyu78/KunOrder/releases/download/v1.1/KunOrderSetup.exe) 提供简体中文安装向导，可选右键菜单、登录启动和桌面快捷方式。
- [KunOrder.exe](https://github.com/Jiboyu78/KunOrder/releases/download/v1.1/KunOrder.exe) 可直接运行，无需安装 Python。
- [SHA256SUMS.txt](https://github.com/Jiboyu78/KunOrder/releases/download/v1.1/SHA256SUMS.txt) 用于核对两个下载文件。可执行文件未进行代码签名。

### 窗口与托盘

- 标题栏最小化默认保留任务栏按钮，关闭窗口默认收起到托盘。两项可单独调整。
- 点击托盘图标或再次打开程序可以恢复窗口。托盘不可用时保留任务栏入口，关闭窗口则直接退出。
- 资源管理器重启后尝试重新注册托盘图标。侧栏、托盘菜单和 Ctrl+Q 都可以退出。

### 文件整理与监控

- 新增逐项预览、重名计数、任务进度、取消和活动记录。按最后修改时间直接归档。
- 修复复制模式移动原件、重复整理生成副本和预览后重名覆盖风险。写入失败会单独报告。
- 修复多个监控目录混用通知、等待时间不生效、停止后仍触发任务和程序打包后设置丢失等问题。

### 升级提示

两个版本共用 `%LOCALAPPDATA%\KunOrder` 中的配置和日志。升级前请退出旧版。首次使用建议先预览，再确定是否保留原件。自动监控与 `--manual` 会直接整理整个指定目录，取消不会回滚已完成的操作。

[使用说明与界面预览](https://github.com/Jiboyu78/KunOrder/blob/v1.1/README.md)
