; WorldWard.exe: a small program with the WorldLoom icon that runs WorldWard-Window.ps1
; (beside it) with no console window, and stays until the game window is closed.
; Built by tools/package_windows_installer.py, which passes VERSION, VERSION4, ICON, OUTPUT.

Unicode True
SilentInstall silent
RequestExecutionLevel user
ManifestDPIAware true
SetCompressor lzma
Name "WorldLoom"
Icon "${ICON}"
OutFile "${OUTPUT}"

VIProductVersion "${VERSION4}"
VIAddVersionKey "ProductName" "WorldLoom"
VIAddVersionKey "CompanyName" "T!DEMarch Studios"
VIAddVersionKey "LegalCopyright" "Copyright (c) 2026 Ian Brent Cameron, trading as T!DEMarch Studios"
VIAddVersionKey "FileDescription" "WorldLoom"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"

Section
  ; Use the 64-bit Windows PowerShell where there is one (this launcher is 32-bit).
  StrCpy $0 "$WINDIR\Sysnative\WindowsPowerShell\v1.0\powershell.exe"
  IfFileExists "$0" +2 0
    StrCpy $0 "$SYSDIR\WindowsPowerShell\v1.0\powershell.exe"
  nsExec::Exec '"$0" -NoProfile -ExecutionPolicy Bypass -File "$EXEDIR\WorldWard-Window.ps1"'
  Pop $1
SectionEnd
