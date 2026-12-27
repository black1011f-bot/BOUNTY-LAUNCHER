#define MyAppName "Bounty Launcher"
#define MyAppVersion "1.0.56"
#define MyAppPublisher "Bounty Gaming"
#define MyAppExeName "BountyLauncher.exe"

[Setup]
AppId={{A4F5D43D-5B5C-4D9C-93A6-BC7C0C53A153}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\BOUNTY CLIENT
DefaultGroupName=Bounty Launcher
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputBaseFilename=Bounty-Launcher-Setup-1.0.56
SetupIconFile=..\Resources\BOUNTY-CLIENT.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
Uninstallable=yes
VersionInfoCompany={#MyAppPublisher}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoDescription=Windows installer for Bounty Launcher

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные задачи:"; Flags: unchecked

[Files]
Source: "..\..\publish\BountyLauncher.exe"; DestDir: "{app}"; DestName: "{#MyAppExeName}"; Flags: ignoreversion

[InstallDelete]
Type: files; Name: "{app}\BOUNTY-CLIENT.exe"
Type: files; Name: "{autoprograms}\BOUNTY CLIENT.lnk"
Type: files; Name: "{autodesktop}\BOUNTY CLIENT.lnk"

[Icons]
Name: "{autoprograms}\Bounty Launcher"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\Bounty Launcher"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить Bounty Launcher"; Flags: postinstall nowait skipifsilent
