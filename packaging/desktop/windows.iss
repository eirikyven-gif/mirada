#ifndef AppVersion
  #define AppVersion "0.4.1"
#endif
[Setup]
AppId=Mirada.Desktop
AppName=Mirada
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Mirada
DefaultGroupName=Mirada
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=..\..\dist
OutputBaseFilename=Mirada-{#AppVersion}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=mirada.ico
UninstallDisplayIcon={app}\Mirada.exe
CloseApplications=yes
[Languages]
Name: "norwegian"; MessagesFile: "compiler:Languages\Norwegian.isl"
[Files]
Source: "..\..\dist\Mirada\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\Mirada"; Filename: "{app}\Mirada.exe"
[Run]
Filename: "{app}\Mirada.exe"; Description: "Start Mirada"; Flags: nowait postinstall skipifsilent
