; Version : passée par la compilation automatique (iscc /DAppVersion=2.6.0),
; sinon la valeur ci-dessous.
#ifndef AppVersion
  #define AppVersion "2026.10"
#endif

[Setup]
AppName=Laser Studio Pro
AppVersion={#AppVersion}
; Propose par défaut le dossier dans Program Files, mais l'utilisateur pourra le changer
DefaultDirName={autopf}\LaserStudioPro
; S'assure que la page de sélection du dossier s'affiche bien pendant l'installation
DisableDirPage=no
DefaultGroupName=Laser Studio Pro

; --- DOSSIER ET NOM DU FICHIER SETUP GÉNÉRÉ ---
; Chemin relatif au dossier de ce script (packaging\windows\) : Setup-LSP a la racine du projet.
OutputDir=..\..\Setup-LSP
OutputBaseFilename=LaserStudioPro_Setup

Compression=lzma
SolidCompression=yes
; Chemin relatif au dossier de ce script (packaging\windows\).
SetupIconFile=..\..\src\laser_studio\resources\laser_studio_pro.ico
; Prévient l'Explorateur que l'association des projets .lsp a changé (section [Registry]).
ChangesAssociations=yes

[Files]
; Copie tout le contenu du dossier généré par PyInstaller (dist\LaserStudioPro, voir build.bat) vers le dossier de destination
Source: "..\..\dist\LaserStudioPro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Laser Studio Pro"; Filename: "{app}\LaserStudioPro.exe"; IconFilename: "{app}\laser_studio_pro.ico"
Name: "{autodesktop}\Laser Studio Pro"; Filename: "{app}\LaserStudioPro.exe"; IconFilename: "{app}\laser_studio_pro.ico"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Tâches supplémentaires"; Flags: unchecked

[Registry]
; Projets Laser Studio Pro (.lsp) : icône, et ouverture par double-clic avec l'application. Retiré à la désinstallation.
Root: HKA; Subkey: "Software\Classes\.lsp\OpenWithProgids"; ValueType: string; ValueName: "LaserStudioPro.Project"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\LaserStudioPro.Project"; ValueType: string; ValueName: ""; ValueData: "Projet Laser Studio Pro"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\LaserStudioPro.Project\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\laser_studio_pro.ico"
Root: HKA; Subkey: "Software\Classes\LaserStudioPro.Project\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\LaserStudioPro.exe"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\LaserStudioPro.exe\SupportedTypes"; ValueType: string; ValueName: ".lsp"; ValueData: ""
