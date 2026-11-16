#define AppName "Khata Desk"
#define AppVersion "1.0.0"
#define AppPublisher "Khata Desk"
#define AppExeName "Khata Desk.exe"

[Setup]
AppId={{53F3BDA8-2C91-4AAB-9E68-160A0C7C5E7B}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=KhataDeskSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\Icons\favicon.ico
WizardSmallImageFile=..\Icons\app-icon-512.png
UninstallDisplayIcon={app}\{#AppExeName}
; DisableWelcomePage and DisableReadyPage keep wizard clean
DisableWelcomePage=no
DisableReadyPage=no

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
; Main application executable (PyInstaller onedir output)
Source: "..\dist\Khata Desk\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion
; All internal DLLs, Python runtime, and bundled packages
Source: "..\dist\Khata Desk\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
; License Manager utility (optional tool for admins)
Source: "..\dist\Khata Desk License Manager.exe"; DestDir: "{app}"; DestName: "Khata Desk License Manager.exe"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}";             Filename: "{app}\{#AppExeName}"
Name: "{group}\License Manager";         Filename: "{app}\Khata Desk License Manager.exe"
Name: "{group}\Uninstall {#AppName}";    Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}";        Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppName} now"; Flags: nowait postinstall skipifsilent

[Code]
var
  LicenseKeyPage: TInputQueryWizardPage;

procedure InitializeWizard;
begin
  { License-key page shown before the user picks an install folder }
  LicenseKeyPage := CreateInputQueryPage(wpWelcome,
    'Activate Your License',
    'Enter the license key provided to you',
    'The key is verified online. Your license is tied to this PC once activated.');
  LicenseKeyPage.Add('License key (XXXX-XXXX-XXXX-XXXX):', False);
end;

{ Require a non-empty key before proceeding }
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = LicenseKeyPage.ID then
  begin
    if Trim(LicenseKeyPage.Values[0]) = '' then
    begin
      MsgBox('Please enter a valid license key to continue.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

{ Save the license key to a local JSON file after installation }
procedure CurStepChanged(CurStep: TSetupStep);
var
  LicenseDir: String;
  LicenseFile: String;
begin
  if CurStep = ssPostInstall then
  begin
    LicenseDir  := ExpandConstant('{localappdata}\KhataDesk');
    LicenseFile := LicenseDir + '\license.json';
    ForceDirectories(LicenseDir);
    if not FileExists(LicenseFile) then
      SaveStringToFile(LicenseFile,
        '{"license_key":"' + Trim(LicenseKeyPage.Values[0]) + '"}',
        False);
  end;
end;