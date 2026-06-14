; KunOrder 安装脚本 - Inno Setup
; 用于创建 Windows 安装包

[Setup]
AppName=KunOrder
AppVersion=1.0
AppPublisher=KunOrder Team
AppPublisherURL=https://github.com/Jiboyu78/KunOrder
AppSupportURL=https://github.com/Jiboyu78/KunOrder
DefaultDirName={pf}\KunOrder
DefaultGroupName=KunOrder
UninstallDisplayIcon={app}\KunOrder.exe
Compression=lzma2/ultra64
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=KunOrderSetup
; 输出安装包文件名
SetupIconFile=..\resources\icon.ico
; 安装包图标（如有）
PrivilegesRequired=admin
; 需要管理员权限（用于注册右键菜单）

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
Source: "..\dist\KunOrder.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\config\default_config.json"; DestDir: "{app}\config"; Flags: onlyifdoesntexist
Source: "..\resources\icon.ico"; DestDir: "{app}\resources"; Flags: ignoreversion

[Icons]
Name: "{group}\KunOrder"; Filename: "{app}\KunOrder.exe"
Name: "{group}\卸载 KunOrder"; Filename: "{uninstallexe}"
Name: "{commondesktop}\KunOrder"; Filename: "{app}\KunOrder.exe"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"
Name: startmenu; Description: "创建开始菜单快捷方式"; GroupDescription: "附加任务:"
Name: contextmenu; Description: "添加到文件夹右键菜单"; GroupDescription: "附加任务:"
Name: autostart; Description: "开机自动启动"; GroupDescription: "附加任务:"

[Registry]
; 右键菜单
Root: HKCR; Subkey: "Directory\shell\KunOrder"; ValueType: string; ValueName: ""; ValueData: "用 KunOrder 整理"; Tasks: contextmenu
Root: HKCR; Subkey: "Directory\shell\KunOrder"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\KunOrder.exe,0"; Tasks: contextmenu
Root: HKCR; Subkey: "Directory\shell\KunOrder\command"; ValueType: string; ValueName: ""; ValueData: """{app}\KunOrder.exe"" --manual ""%1"""; Tasks: contextmenu

; 开机自启
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "KunOrder"; ValueData: """{app}\KunOrder.exe"" --minimized"; Tasks: autostart

[Run]
Filename: "{app}\KunOrder.exe"; Description: "启动 KunOrder"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: dir; Name: "{app}"
Type: reg; Name: "HKCR\Directory\shell\KunOrder"
Type: reg; Name: "HKCU\Software\Microsoft\Windows\CurrentVersion\Run\KunOrder"