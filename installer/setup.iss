[Setup]
AppName=文件整理工具
AppVersion=1.0
AppPublisher=你的姓名
DefaultDirName={pf}\文件整理工具
DefaultGroupName=文件整理工具
UninstallDisplayIcon={app}\FileOrganizer.exe
Compression=lzma2
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=FileOrganizerSetup
LicenseFile=..\LICENSE.txt

[Files]
Source: "..\dist\FileOrganizer.exe"; DestDir: "{app}"
Source: "..\config\default_config.json"; DestDir: "{app}\config"
Source: "..\src\gui\resources\icon.ico"; DestDir: "{app}\resources"

[Icons]
Name: "{group}\文件整理工具"; Filename: "{app}\FileOrganizer.exe"
Name: "{commondesktop}\文件整理工具"; Filename: "{app}\FileOrganizer.exe"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"
Name: startmenu; Description: "创建开始菜单快捷方式"; GroupDescription: "附加任务:"
Name: contextmenu; Description: "添加到文件夹右键菜单"; GroupDescription: "附加任务:"
Name: autostart; Description: "开机自动启动"; GroupDescription: "附加任务:"

[Registry]
Root: HKCR; Subkey: "Directory\shell\FileOrganizer"; ValueType: string; ValueName: ""; ValueData: "用文件整理工具整理"; Tasks: contextmenu
Root: HKCR; Subkey: "Directory\shell\FileOrganizer"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\FileOrganizer.exe,0"; Tasks: contextmenu
Root: HKCR; Subkey: "Directory\shell\FileOrganizer\command"; ValueType: string; ValueName: ""; ValueData: """{app}\FileOrganizer.exe"" --manual ""%1"""

Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "FileOrganizer"; ValueData: """{app}\FileOrganizer.exe"" --minimized"; Tasks: autostart

[UninstallDelete]
Type: dir; Name: "{app}"
Type: reg; Name: "HKCR\Directory\shell\FileOrganizer"
Type: reg; Name: "HKCU\Software\Microsoft\Windows\CurrentVersion\Run\FileOrganizer"