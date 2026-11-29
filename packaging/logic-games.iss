; Inno Setup script for the Windows installer (logic-games-windows-setup.exe).
;
; Build (after `pyinstaller logic-games.spec --noconfirm` made dist\logic-games):
;   iscc /DAppVersion=0.2.0 packaging\logic-games.iss
; The release workflow does this and passes the version from the tag (pyproject.toml on a
; manual run).
;
; AppId below is fixed for this game forever; the [Languages] list follows i18n.LANGUAGES.

#ifndef AppVersion
  #define AppVersion "0.0.0-dev"
#endif
#define MyAppName "Logic Games"
#define MyExeName "logic-games.exe"

[Setup]
; Fixed for this game forever: it is how Windows (and a newer installer) recognizes the install.
AppId={{8449D3E7-8F57-439C-89D4-AC5701BF9ABA}
AppName={#MyAppName}
AppVersion={#AppVersion}
AppPublisher=VectorViolet
; Installs for all users into Program Files by default (the setup asks for admin rights); its
; dialog also offers "only for me", which installs per-user ({autopf} then maps to the user's
; Programs folder).
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\logic-games
; Always show the folder page, so players can pick e.g. C:\Games.
DisableDirPage=no
DisableProgramGroupPage=yes
; Language dialog at the start. Only the list is synced with i18n.LANGUAGES (a test checks it);
; the choice here does not set the game's language.
ShowLanguageDialog=yes
UsePreviousLanguage=no
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyExeName}
OutputDir=..\installer-out
OutputBaseFilename=logic-games-windows-setup
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
; One entry per language code in i18n.LANGUAGES, named by that code.
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; An update must not leave files the new build no longer ships (the game finds languages and
; old DLLs would sit beside the new ones). Saves of this build are in %APPDATA%. Version
; 0.1.0 kept them in _internal\saves, so installing over an old unzipped folder deletes those
; (accepted by the owner, like Highrise's; README and ADR 0002 say so).
; Only where our own exe already is, so a folder the player picked that holds something else
; (say C:\Games with another game's _internal) is never wiped.
Type: filesandordirs; Name: "{app}\_internal"; Check: IsOurInstall

[Files]
; The whole PyInstaller onedir output, including _internal.
Source: "..\dist\logic-games\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

; The uninstaller removes only what the installer put in the install folder (and the shortcuts).
; The saves live in %APPDATA%\VectorViolet\logic-games\saves, outside this folder, so
; it stays after an uninstall or an update: nothing here touches it.

[Code]
// True when the chosen folder already holds a Logic Games install (an update or a reinstall).
function IsOurInstall: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\{#MyExeName}'));
end;
