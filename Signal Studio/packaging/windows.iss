#ifndef AppVersion
  #error AppVersion required
#endif
[Setup]
AppId=SignalStudio.Desktop
AppName=Signal Studio
AppVersion={#AppVersion}
AppPublisher=Signal Studio
AppPublisherURL=https://github.com/andreiezlatan-crypto/Signal-Studio
DefaultDirName={localappdata}\Programs\Signal Studio
DefaultGroupName=Signal Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Output}
OutputBaseFilename=SignalStudio-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\assets\icons\signalstudio.ico
UninstallDisplayIcon={app}\SignalStudio.exe
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "{#BuildRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
[Icons]
Name: "{group}\Signal Studio"; Filename: "{app}\SignalStudio.exe"; IconFilename: "{app}\SignalStudio.exe"; AppUserModelID: "com.signalstudio.desktop"
Name: "{autodesktop}\Signal Studio"; Filename: "{app}\SignalStudio.exe"; IconFilename: "{app}\SignalStudio.exe"; AppUserModelID: "com.signalstudio.desktop"; Tasks: desktopicon
[Run]
Filename: "{app}\SignalStudio.exe"; Description: "Launch Signal Studio"; Flags: nowait postinstall skipifsilent
Filename: "{app}\SignalStudio.exe"; Flags: nowait; Check: RestartAfterUpdate
[Code]
function RestartAfterUpdate: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:RESTART|0}') = '1');
end;
