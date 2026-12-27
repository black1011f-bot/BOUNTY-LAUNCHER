#define MyAppName "BOUNTY CLIENT"
#define MyAppVersion "1.0.53"
#define MyAppPublisher "Bounty Gaming"
#define MyAppExeName "BOUNTY-CLIENT.exe"

[Setup]
AppId={{A4F5D43D-5B5C-4D9C-93A6-BC7C0C53A153}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\BOUNTY CLIENT
DefaultGroupName=BOUNTY CLIENT
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputBaseFilename=BOUNTY-CLIENT-Setup-1.0.53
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
VersionInfoDescription=Windows installer for BOUNTY CLIENT

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные задачи:"; Flags: unchecked

[Files]
Source: "..\..\publish\BOUNTY-CLIENT-Windows-1.0.53.exe"; DestDir: "{app}"; DestName: "{#MyAppExeName}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\BOUNTY CLIENT"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\BOUNTY CLIENT"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить BOUNTY CLIENT"; Flags: postinstall nowait skipifsilent
