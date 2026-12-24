#ifndef KunVersion
  #define KunVersion GetStringFileInfo("..\dist\KunOrder.exe", "ProductVersion")
#endif

[Setup]
AppId=KunOrder
AppName=KunOrder
AppVersion={#KunVersion}
VersionInfoVersion={#KunVersion}.0.0
AppPublisher=KunOrder
AppPublisherURL=https://github.com/Jiboyu78/KunOrder
AppSupportURL=https://github.com/Jiboyu78/KunOrder/issues
DefaultDirName={localappdata}\Programs\KunOrder
DefaultGroupName=KunOrder
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
UninstallDisplayIcon={app}\KunOrder.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
OutputDir=..\dist
OutputBaseFilename=KunOrderSetup
SetupIconFile=..\resources\icon.ico

[Languages]
#ifdef ChineseMessages
Name: "zhcn"; MessagesFile: "{#ChineseMessages}"
#else
Name: "english"; MessagesFile: "compiler:Default.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; Flags: unchecked
Name: "contextmenu"; Description: "添加文件夹右键菜单（先预览）"; Flags: unchecked
Name: "autostart"; Description: "登录 Windows 后自动启动"; Flags: unchecked

[Files]
Source: "..\dist\KunOrder.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\KunOrder"; Filename: "{app}\KunOrder.exe"
Name: "{userdesktop}\KunOrder"; Filename: "{app}\KunOrder.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Classes\Directory\shell\KunOrder"; ValueType: string; ValueData: "用 KunOrder 预览整理"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\KunOrder"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\KunOrder.exe,0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\KunOrder\command"; ValueType: string; ValueData: """{app}\KunOrder.exe"" --preview ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "KunOrder"; ValueData: """{app}\KunOrder.exe"""; Tasks: autostart

[Run]
Filename: "{app}\KunOrder.exe"; Description: "启动 KunOrder"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Key, Value: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    Key := 'Software\Microsoft\Windows\CurrentVersion\Run';
    if RegQueryStringValue(HKCU, Key, 'KunOrder', Value) then
      if Pos(Lowercase(ExpandConstant('{app}\KunOrder.exe')), Lowercase(Value)) > 0 then
        RegDeleteValue(HKCU, Key, 'KunOrder');
  end;
end;
