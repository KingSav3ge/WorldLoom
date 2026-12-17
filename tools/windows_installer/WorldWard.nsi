; WorldLoom installer for Windows (NSIS 3). Built by tools/package_windows_installer.py,
; which passes VERSION, VERSION4, STAGE_FILES (the unpacked Windows package), FILELIST (the
; generated list of installed files), LICENSE_FILE, ICON and OUTPUT.
;
; Installs for the current user only, with no administrator prompt, because WorldLoom
; keeps saves beside its program files and must be able to write there. Uninstalling
; removes exactly the files this installer placed; saved games stay unless the player
; asks to delete them.

Unicode True
SetCompressor lzma
RequestExecutionLevel user
ManifestDPIAware true

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "${FILELIST}"

!define APP_NAME "WorldLoom"
!define PUBLISHER "T!DEMarch Studios"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorldWard"

Name "${APP_NAME} ${VERSION} Pre-Alpha"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\WorldWard"
InstallDirRegKey HKCU "${UNINSTALL_KEY}" "InstallLocation"
BrandingText "${PUBLISHER}"

VIProductVersion "${VERSION4}"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "Copyright (c) 2026 Ian Brent Cameron, trading as T!DEMarch Studios"
VIAddVersionKey "FileDescription" "${APP_NAME} ${VERSION} Pre-Alpha Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "This sets up ${APP_NAME} ${VERSION} Pre-Alpha, with the Fulcrum Engine, for your Windows account. Nothing else needs to be installed, and no administrator password is asked for.$\r$\n$\r$\nWorldLoom runs privately on this computer and opens in its own window.$\r$\n$\r$\nIf WorldLoom is open now, close its window before you continue. Saved games from an earlier install are kept."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Start WorldLoom now"
!define MUI_FINISHPAGE_RUN_FUNCTION StartWorldWard

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${LICENSE_FILE}"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function StartWorldWard
  Exec '"$INSTDIR\WorldWard.exe"'
FunctionEnd

Section "WorldLoom" SecMain
  SectionIn RO
  ; Take out the files of an earlier install first, so nothing stale is left behind.
  ; Its own list is used, run in place and silently; saves are never touched here.
  IfFileExists "$INSTDIR\Uninstall.exe" 0 +2
    ExecWait '"$INSTDIR\Uninstall.exe" /S _?=$INSTDIR'
  SetOutPath "$INSTDIR"
  File /r "${STAGE_FILES}"
  File "/oname=WorldWard.ico" "${ICON}"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ; WorldWard.exe opens the game in its own window. The browser way stays available.
  ; The product was named WorldWard until 11 December 2026: the program folder, file
  ; names and the Windows entry keep that name so earlier installs and their saves
  ; carry over, and shortcuts left under the old name are replaced.
  Delete "$SMPROGRAMS\WorldWard.lnk"
  Delete "$SMPROGRAMS\WorldWard (in browser).lnk"
  IfFileExists "$DESKTOP\WorldWard.lnk" 0 +3
    Delete "$DESKTOP\WorldWard.lnk"
    CreateShortcut "$DESKTOP\WorldLoom.lnk" "$INSTDIR\WorldWard.exe" "" "$INSTDIR\WorldWard.ico" 0
  CreateShortcut "$SMPROGRAMS\WorldLoom.lnk" "$INSTDIR\WorldWard.exe" "" "$INSTDIR\WorldWard.ico" 0
  CreateShortcut "$SMPROGRAMS\WorldLoom (in browser).lnk" "$INSTDIR\Start-WorldWard.cmd" "" "$INSTDIR\WorldWard.ico" 0
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME} ${VERSION} Pre-Alpha"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\WorldWard.ico"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "EstimatedSize" "$0"
SectionEnd

Section "Desktop shortcut" SecDesktop
  CreateShortcut "$DESKTOP\WorldLoom.lnk" "$INSTDIR\WorldWard.exe" "" "$INSTDIR\WorldWard.ico" 0
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} "WorldLoom, the Fulcrum Engine, the catalogue and the Python it runs on."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "Put a WorldLoom shortcut on your desktop. One is always added to the Start menu."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  !insertmacro WORLDWARD_REMOVE_INSTALLED_FILES
  Delete "$INSTDIR\WorldWard.ico"
  ; Saved games, settings and logs are the player's. Keep them unless asked; a silent
  ; uninstall (also used when a newer version installs over this one) always keeps them.
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Also delete your saved games, settings and logs?$\r$\n$\r$\nChoose No to keep them in:$\r$\n$INSTDIR" /SD IDNO IDNO KeepData
    RMDir /r "$INSTDIR\WorldWard\saves"
    RMDir /r "$INSTDIR\WorldWard\cache"
    RMDir /r "$INSTDIR\FulcrumEngine\live"
    RMDir /r "$INSTDIR\FulcrumEngine\backups"
    RMDir /r "$LOCALAPPDATA\WorldWard\window"
    RMDir "$LOCALAPPDATA\WorldWard"
  KeepData:
  !insertmacro WORLDWARD_REMOVE_INSTALLED_FOLDERS
  ; When a newer version is installing over this one (run in place with _?=), the
  ; shortcuts and the Windows entry stay: the new install rewrites them.
  ${GetParameters} $0
  ${GetOptions} "$0" "_?=" $1
  IfErrors 0 Done
    Delete "$SMPROGRAMS\WorldLoom.lnk"
    Delete "$SMPROGRAMS\WorldLoom (in browser).lnk"
    Delete "$DESKTOP\WorldLoom.lnk"
    Delete "$SMPROGRAMS\WorldWard.lnk"
    Delete "$SMPROGRAMS\WorldWard (in browser).lnk"
    Delete "$DESKTOP\WorldWard.lnk"
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR\WorldWard"
    RMDir "$INSTDIR\FulcrumEngine"
    RMDir "$INSTDIR"
  Done:
SectionEnd
