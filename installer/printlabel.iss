; Inno Setup script for the Windows installer.
;
;   python -m PyInstaller --noconfirm printlabel-app.spec
;   ISCC /DAppVersion=2.0.0 installer\printlabel.iss
;
; Writes dist\printlabel-setup-<version>.exe. It installs for the current user
; only, so it needs no administrator rights.

#ifndef AppVersion
  #error Pass the version: ISCC /DAppVersion=x.y.z installer\printlabel.iss
#endif

#define AppName "P-touch Label Printer"

[Setup]
; Identifies the program to Windows across versions. Never change it.
AppId={{C2953DB0-C839-49E3-AFD5-0A6775D2F859}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=PhilippCHBE
AppPublisherURL=https://github.com/PhilippCHBE/brother-printlabel
AppSupportURL=https://github.com/PhilippCHBE/brother-printlabel/issues
DefaultDirName={autopf}\brother-printlabel
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=printlabel-setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesEnvironment=yes
; Held by the running window (pyinstaller_gui_entry.py): setup and uninstall
; ask to close it first.
AppMutex=brother-printlabel-gui
UninstallDisplayIcon={app}\printlabel-gui.exe
UninstallDisplayName={#AppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
english.AddToPath=Make the &printlabel command available in terminals (adds the folder to PATH)
german.AddToPath=Befehl &printlabel im Terminal verfügbar machen (Ordner zu PATH hinzufügen)

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "addtopath"; Description: "{cm:AddToPath}"

[Files]
Source: "..\dist\printlabel-app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\printlabel-gui.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\printlabel-gui.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\printlabel-gui.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  EnvironmentKey = 'Environment';

function PathEntries(): String;
begin
  if not RegQueryStringValue(HKEY_CURRENT_USER, EnvironmentKey, 'Path', Result) then
    Result := '';
end;

function OnPath(Folder: String): Boolean;
begin
  Result := Pos(';' + Uppercase(Folder) + ';', ';' + Uppercase(PathEntries()) + ';') > 0;
end;

procedure AddToPath(Folder: String);
var
  Entries: String;
begin
  if OnPath(Folder) then
    exit;
  Entries := PathEntries();
  if (Entries <> '') and (Entries[Length(Entries)] <> ';') then
    Entries := Entries + ';';
  RegWriteExpandStringValue(HKEY_CURRENT_USER, EnvironmentKey, 'Path', Entries + Folder);
end;

procedure RemoveFromPath(Folder: String);
var
  Entries: String;
  Start: Integer;
begin
  Entries := ';' + PathEntries() + ';';
  Start := Pos(';' + Uppercase(Folder) + ';', Uppercase(Entries));
  if Start = 0 then
    exit;
  Delete(Entries, Start, Length(Folder) + 1);
  { Take the two guard semicolons off again. }
  Entries := Copy(Entries, 2, Length(Entries) - 2);
  RegWriteExpandStringValue(HKEY_CURRENT_USER, EnvironmentKey, 'Path', Entries);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    AddToPath(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RemoveFromPath(ExpandConstant('{app}'));
end;
