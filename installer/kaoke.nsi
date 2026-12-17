; Kaoke Typing installer. Adapted from the upstream Weasel 0.17.4 install.nsi
; in the fork's output/ folder, with every Weasel identity replaced
; (docs/identity.md); it never touches Weasel's keys, folders or files.
;
;   makensis /DPRODUCT_VERSION=<v> installer/kaoke.nsi
;     -> installer/archives/kaoke-typing-<v>-installer.exe
;   Optional: /DFILE_VERSION=a.b.c.d (default "<v>.0", so <v> must then be a.b.c)
;
; Inputs, relative to this file (makensis runs in the script's folder):
;   ..\weasel\output\   weasel/build.bat output (x86, x64 and ARM64 builds)
;   build\data\         python installer/prepare_data.py --out installer/build/data
;   icons\kaoke.ico     python tools/make_icons.py
;
; Install: stop the running server -> copy files -> KaokeSetup.exe /account
; (who runs the installer) -> KaokeSetup.exe /i (first install by the desktop
; user) or /s (silent, upgrade, or another account) -> KaokeDeployer.exe
; /deploy (desktop user only) -> start KaokeServer.exe un-elevated as the
; desktop user (not when there is none, e.g. SYSTEM). Elevated, the installer
; does only machine-wide work; KaokeServer.exe adds Kaoke to each user's
; language list itself (docs/identity.md, "Per-user registration"). The
; install folder is fixed (no directory page; /D= is ignored). Uninstall keeps
; the user's data (%AppData%\KaokeTyping or the folder chosen in setup). A
; silent install or uninstall that needs a restart (a TSF DLL was in use, I5)
; exits with 3010.

Unicode true

!include FileFunc.nsh
!include LogicLib.nsh
!include MUI2.nsh
!include x64.nsh
!include WinVer.nsh

;--------------------------------
; General

!ifndef PRODUCT_VERSION
  !error "Pass the version: makensis /DPRODUCT_VERSION=<version> kaoke.nsi"
!endif
!ifndef FILE_VERSION
  !define FILE_VERSION "${PRODUCT_VERSION}.0"
!endif

!define PRODUCT_NAME "Kaoke Typing"
!define PUBLISHER "Kaoke Typing project"
!define REG_KEY "Software\KaokeTyping"
!define REG_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\KaokeTyping"
!define REG_RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define RUN_VALUE "KaokeServer"
!define BIN "..\weasel\output"
!define DATA "build\data"
; prepare_data.py's marker file (installer/prepare_data.py OUT_MARKER); not shipped.
!define DATA_MARKER ".kaoke-prepare-data"

; Refuse to build from incomplete or wrong data (Global Constraints).
!if ! /FileExists "${DATA}\lao_karaoke.schema.yaml"
  !error "${DATA} is missing; run: python installer/prepare_data.py --out installer/build/data"
!endif
!if ! /FileExists "${DATA}\weasel.yaml"
  !error "${DATA}\weasel.yaml is missing; rerun installer/prepare_data.py"
!endif
!if /FileExists "${DATA}\default.custom.yaml"
  !error "${DATA}\default.custom.yaml must never be shipped"
!endif

Name "Kaoke Typing ${PRODUCT_VERSION}"
!system 'if not exist archives mkdir archives' = 0
OutFile "archives\kaoke-typing-${PRODUCT_VERSION}-installer.exe"
; Placeholder only: .onInit always sets $INSTDIR (D3).
InstallDir "$PROGRAMFILES64\KaokeTyping"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
BrandingText "${PRODUCT_NAME} ${PRODUCT_VERSION}"

!define MUI_ICON "icons\kaoke.ico"
!define MUI_UNICON "icons\kaoke.ico"

Var UseX64 ; 1: install the x64 server/deployer/rime.dll, 0: the Win32 ones
Var Upgrade
; KaokeSetup.exe /account: 0 the installer runs as the user at the desktop
; (elevated or not), 1 as another account (over-the-shoulder UAC) or cannot
; tell, 2 there is no desktop user (SYSTEM, e.g. /S deployment).
Var Account

;--------------------------------
; Pages (no directory page: the install folder is fixed)

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

VIProductVersion "${FILE_VERSION}"
VIAddVersionKey /LANG=${LANG_ENGLISH} "ProductName" "${PRODUCT_NAME}"
VIAddVersionKey /LANG=${LANG_ENGLISH} "CompanyName" "${PUBLISHER}"
VIAddVersionKey /LANG=${LANG_ENGLISH} "FileDescription" "${PRODUCT_NAME} installer"
VIAddVersionKey /LANG=${LANG_ENGLISH} "FileVersion" "${FILE_VERSION}"
VIAddVersionKey /LANG=${LANG_ENGLISH} "ProductVersion" "${PRODUCT_VERSION}"
VIAddVersionKey /LANG=${LANG_ENGLISH} "LegalCopyright" "GPL-3.0; Copyleft RIME Developers, ${PUBLISHER}"

;--------------------------------
; Stop KaokeServer.exe: ask this user's server to quit, then end any left
; (other users' servers, or one a TSF client restarted). Only KaokeServer.exe.

!macro STOP_SERVER un
Function ${un}StopServer
  Push $1
  Push $2
  ${If} ${FileExists} "$INSTDIR\KaokeServer.exe"
    ExecWait '"$INSTDIR\KaokeServer.exe" /quit'
    ; /quit returns once it has asked; give this desktop's server (its IPC
    ; window) up to 3 s to exit, so the log below tells a clean /quit from a
    ; refused one (manual test 13E step 5).
    StrCpy $1 0
    ${Do}
      FindWindow $2 "KaokeTypingIPCWindow_1.0"
      ${If} $2 = 0
      ${OrIf} $1 >= 10
        ${ExitDo}
      ${EndIf}
      IntOp $1 $1 + 1
      Sleep 300
    ${Loop}
  ${EndIf}
  nsExec::Exec '"$SYSDIR\taskkill.exe" /F /IM KaokeServer.exe'
  Pop $0
  DetailPrint "taskkill /IM KaokeServer.exe exit code: $0 (128: none was running after /quit)"
  Pop $2
  Pop $1
FunctionEnd
!macroend
!insertmacro STOP_SERVER ""
!insertmacro STOP_SERVER "un."

;--------------------------------
; I5: is a restart needed for the TSF DLLs? KaokeSetup.exe replaces or
; deletes kaoke*.dll in the system folders; a DLL that a running program has
; loaded cannot be, so it renames it to <name>.old.<n> and has Windows delete
; that at the next restart (and deletes such copies of earlier runs when it
; can). So a kaoke*.dll.old.* still there afterwards (or, for the uninstall,
; any kaoke*.dll* left) is exactly a DLL that waits for the restart. Push the
; pattern; returns the first file found, or "" (none), on the stack.

!macro _FIND_KAOKE_SYSTEM_FILE dir
  ${If} $R2 == ""
    ClearErrors
    FindFirst $R0 $R1 "${dir}\$R3"
    ${IfNot} ${Errors}
    ${AndIf} $R1 != ""
      StrCpy $R2 "${dir}\$R1"
    ${EndIf}
    ${If} $R0 != ""
      FindClose $R0
    ${EndIf}
  ${EndIf}
!macroend

!macro FIND_KAOKE_SYSTEM_FILE un
Function ${un}FindKaokeSystemFile
  Exch $R3
  Push $R0
  Push $R1
  Push $R2
  StrCpy $R0 ""
  StrCpy $R2 ""
  ; The real System32 (not SysWOW64) for this 32-bit installer.
  ${If} ${RunningX64}
    ${DisableX64FSRedirection}
  ${EndIf}
  !insertmacro _FIND_KAOKE_SYSTEM_FILE "$WINDIR\System32"
  !insertmacro _FIND_KAOKE_SYSTEM_FILE "$WINDIR\SysWOW64"
  !insertmacro _FIND_KAOKE_SYSTEM_FILE "$WINDIR\SysArm32"
  ${If} ${RunningX64}
    ${EnableX64FSRedirection}
  ${EndIf}
  StrCpy $R3 $R2
  Pop $R2
  Pop $R1
  Pop $R0
  Exch $R3
FunctionEnd
!macroend
!insertmacro FIND_KAOKE_SYSTEM_FILE ""
!insertmacro FIND_KAOKE_SYSTEM_FILE "un."

;--------------------------------

Function .onInit
  ${IfNot} ${AtLeastWin8.1}
    ${IfNot} ${Silent}
      MessageBox MB_OK|MB_ICONSTOP "Kaoke Typing needs Windows 8.1 or later."
    ${EndIf}
    SetErrorLevel 1
    Quit
  ${EndIf}

  ; Same choice as upstream: the x64 build on x64 Windows and on Windows 11
  ; ARM64 (x64 emulation), the Win32 build otherwise. The folder follows the
  ; server's bitness. Always set, so /D= cannot move it (D3).
  StrCpy $UseX64 0
  ${If} ${IsNativeAMD64}
    StrCpy $UseX64 1
  ${ElseIf} ${IsNativeARM64}
  ${AndIf} ${AtLeastWin11}
    StrCpy $UseX64 1
  ${EndIf}
  ${If} $UseX64 = 1
    StrCpy $INSTDIR "$PROGRAMFILES64\KaokeTyping"
  ${Else}
    StrCpy $INSTDIR "$PROGRAMFILES\KaokeTyping"
  ${EndIf}
FunctionEnd

Section "Kaoke Typing" SecMain
  SectionIn RO

  ; Upgrade: stop the server; KaokeSetup.exe /s below replaces the TSF DLLs in
  ; the system folders (a DLL in use is renamed and deleted at restart) and
  ; registers them again. No /u first: that would take Kaoke out of the
  ; language list and put it back. User data and the HKCU choices (e.g.
  ; RimeUserDir) are kept.
  Call StopServer
  StrCpy $Upgrade 0
  ${If} ${FileExists} "$INSTDIR\KaokeSetup.exe"
    StrCpy $Upgrade 1
  ${EndIf}

  SetOverwrite on
  SetOutPath "$INSTDIR"
  File "${BIN}\KaokeSetup.exe"
  File "${BIN}\start_service.bat"
  File "${BIN}\stop_service.bat"
  ; TSF DLLs; KaokeSetup.exe copies them to System32/SysWOW64 and registers them.
  File "${BIN}\kaoke.dll"
  ${If} ${RunningX64}
    File "${BIN}\kaokex64.dll"
  ${EndIf}
  ${If} ${IsNativeARM64}
    File "${BIN}\kaokeARM.dll"
    File "${BIN}\kaokeARM64.dll"
    File "${BIN}\kaokeARM64X.dll"
  ${EndIf}
  ${If} $UseX64 = 1
    File "${BIN}\KaokeServer.exe"
    File "${BIN}\KaokeDeployer.exe"
    File "${BIN}\rime.dll"
    File "${BIN}\WinSparkle.dll"
  ${Else}
    File "${BIN}\Win32\KaokeServer.exe"
    File "${BIN}\Win32\KaokeDeployer.exe"
    File "${BIN}\Win32\rime.dll"
    File "${BIN}\Win32\WinSparkle.dll"
  ${EndIf}

  ; Letter table page and its all-users Start menu shortcut. The script runs
  ; in the current context; only the shortcut lines use the all-users one.
  File "KaokeTable.html"
  SetShellVarContext all
  CreateDirectory "$SMPROGRAMS\Kaoke Typing"
  CreateShortcut "$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk" "$INSTDIR\KaokeTable.html"
  SetShellVarContext current

  ; Shared RIME data (schemas, prelude, weasel.yaml, licences). Replaced as a
  ; whole; the user's data lives elsewhere.
  RMDir /r "$INSTDIR\data"
  SetOutPath "$INSTDIR\data"
  File /r /x ${DATA_MARKER} "${DATA}\*"
  SetOutPath "$INSTDIR"

  ; Uninstall entry first, so a failed registration can still be uninstalled.
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "DisplayName" "${PRODUCT_NAME}"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "DisplayIcon" '"$INSTDIR\KaokeServer.exe"'
  WriteRegStr HKLM "${REG_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "URLInfoAbout" "https://github.com/panngeun6531/kaoke-typing"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${REG_UNINST_KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKLM "${REG_UNINST_KEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKLM "${REG_UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKLM "${REG_UNINST_KEY}" "NoRepair" 1

  ; Who runs this installer? The per-user steps (user-folder dialog, deploy,
  ; server) are for the user at the desktop, not for SYSTEM or another admin.
  ClearErrors
  ExecWait '"$INSTDIR\KaokeSetup.exe" /account' $Account
  ${If} ${Errors}
    StrCpy $Account 2
  ${EndIf}
  DetailPrint "KaokeSetup.exe /account: $Account"

  ; Register the Lao (0x0454) TSF profile (machine-wide). /i may show the
  ; user-folder dialog and an "installation completed" message, so only on a
  ; first, interactive install by the desktop user; /s never shows anything
  ; (silent, upgrade, another account). KaokeSetup adds Kaoke to the language
  ; list only as the desktop user; otherwise KaokeServer.exe does it at its
  ; first start as the user. If KaokeSetup.exe cannot be started, ExecWait
  ; sets the error flag and leaves $0 unchanged, so both count as a failure.
  ${If} ${Silent}
  ${OrIf} $Upgrade = 1
  ${OrIf} $Account <> 0
    ClearErrors
    ExecWait '"$INSTDIR\KaokeSetup.exe" /s' $0
  ${Else}
    ClearErrors
    ExecWait '"$INSTDIR\KaokeSetup.exe" /i' $0
  ${EndIf}
  ${If} ${Errors}
  ${OrIf} $0 != 0
    ${IfNot} ${Silent}
      MessageBox MB_OK|MB_ICONSTOP "Kaoke Typing could not register its input method (KaokeSetup.exe exit code $0)."
    ${EndIf}
    SetErrorLevel 3
    Abort "KaokeSetup.exe failed (exit code $0)"
  ${EndIf}

  ; Build the RIME data (no window) into the user folder of the account that
  ; runs it, so only as the desktop user. Otherwise KaokeServer.exe deploys
  ; the user's folder itself when it first starts as the user.
  ; m6: this installer runs elevated, and an elevated KaokeDeployer never
  ; touches the user folder (L1): it starts itself again un-elevated through
  ; the desktop shell and exits with 2 at once. The deploy then runs on its
  ; own, after this line, and its result cannot be seen here: say so rather
  ; than log a 0 that would read as "deployed". 0 or 1 come only from a
  ; deployer that did the work here (the whole desktop runs elevated).
  ${If} $Account = 0
    ClearErrors
    ExecWait '"$INSTDIR\KaokeDeployer.exe" /deploy' $0
    ${If} ${Errors}
      DetailPrint "KaokeDeployer.exe /deploy could not be started; KaokeServer.exe deploys the user folder when it starts."
    ${ElseIf} $0 = 2
      DetailPrint "KaokeDeployer.exe /deploy handed to the desktop shell: the deploy runs un-elevated in the background (asynchronous; its result is not known to this installer)."
    ${ElseIf} $0 = 0
      DetailPrint "KaokeDeployer.exe /deploy finished here: exit code 0 (deployed)."
    ${Else}
      DetailPrint "KaokeDeployer.exe /deploy exit code: $0 (not deployed by this run; KaokeServer.exe deploys the user folder when it starts)."
    ${EndIf}
  ${Else}
    DetailPrint "KaokeDeployer.exe /deploy skipped: not the desktop user's account"
  ${EndIf}

  ; Start the server now and at every sign-in. The Run value is read by
  ; 64-bit Windows from the 64-bit registry view.
  ${If} ${RunningX64}
    SetRegView 64
  ${EndIf}
  WriteRegStr HKLM "${REG_RUN_KEY}" "${RUN_VALUE}" '"$INSTDIR\KaokeServer.exe"'
  SetRegView 32
  ; Start it now un-elevated, as the desktop user: explorer.exe hands the
  ; file to the running shell, which starts it with the shell's token (also
  ; when the installer is elevated as another admin). Without a desktop user
  ; (SYSTEM) it starts at the next sign-in, or when an app first uses Kaoke
  ; (start_service.bat). FIELD-4: this and the Run value are plain starts,
  ; which exit if a server already runs (only KaokeServer.exe /restart
  ; replaces one, and explorer.exe passes no arguments); StopServer above
  ; ended every server before the files were replaced.
  ${If} $Account <> 2
    Exec '"$WINDIR\explorer.exe" "$INSTDIR\KaokeServer.exe"'
  ${Else}
    DetailPrint "KaokeServer.exe not started: no desktop user"
  ${EndIf}

  ; I5: ask for a restart only if a TSF DLL was in use (KaokeSetup left a
  ; kaoke*.dll.old.* copy for the restart), not on every upgrade.
  Push "kaoke*.dll.old.*"
  Call FindKaokeSystemFile
  Pop $0
  ${If} $0 != ""
    DetailPrint "In use until the next restart: $0"
    SetRebootFlag true
  ${EndIf}
  ; A silent install that needs a restart says so in its exit code
  ; (ERROR_SUCCESS_REBOOT_REQUIRED), as deployment tools expect.
  ${If} ${Silent}
  ${AndIf} ${RebootFlag}
    SetErrorLevel 3010
  ${EndIf}
SectionEnd

;--------------------------------
; Uninstaller

Function un.onInit
  ; Delete only from our own folder.
  ${IfNot} ${FileExists} "$INSTDIR\KaokeSetup.exe"
    ${IfNot} ${Silent}
      MessageBox MB_OK|MB_ICONSTOP "Kaoke Typing is not installed in $INSTDIR."
    ${EndIf}
    SetErrorLevel 2
    Quit
  ${EndIf}
FunctionEnd

Section "Uninstall"
  Call un.StopServer
  ; Unregister the TSF profile, remove Lao from the language list, delete the
  ; system-folder DLLs and HKLM\Software\KaokeTyping.
  ; FIELD-3: a non-zero exit means regsvr32 /u failed or something could not
  ; be removed; KaokeSetup has then already deleted our TIP and CLSID keys
  ; directly and scheduled locked DLLs for deletion at restart. Report it and
  ; finish the uninstall anyway: stopping here would leave a half-removed
  ; Kaoke without its uninstaller.
  ClearErrors
  ExecWait '"$INSTDIR\KaokeSetup.exe" /u' $0
  ${If} ${Errors}
    DetailPrint "WARNING: KaokeSetup.exe /u could not run; the Kaoke text service may still be registered."
  ${ElseIf} $0 <> 0
    DetailPrint "WARNING: KaokeSetup.exe /u exit code: $0; unregistering was incomplete (see docs/testing/manual-install-test.md, uninstall checks)."
  ${Else}
    DetailPrint "KaokeSetup.exe /u exit code: 0"
  ${EndIf}
  ; I5: a DLL still loaded by a running program is deleted at the restart.
  Push "kaoke*.dll*"
  Call un.FindKaokeSystemFile
  Pop $0
  ${If} $0 != ""
    DetailPrint "Deleted at the next restart: $0"
    SetRebootFlag true
  ${EndIf}
  ; A program may have restarted the server in the meantime.
  Call un.StopServer

  ${If} ${RunningX64}
    SetRegView 64
  ${EndIf}
  DeleteRegValue HKLM "${REG_RUN_KEY}" "${RUN_VALUE}"
  DeleteRegKey HKLM "Software\KaokeTyping"
  SetRegView 32
  DeleteRegKey HKLM "Software\KaokeTyping"
  DeleteRegKey HKCU "Software\KaokeTyping"
  DeleteRegKey HKLM "${REG_UNINST_KEY}"

  ; Program files only. The user's data (%AppData%\KaokeTyping or the folder
  ; chosen in setup) is theirs and stays.
  SetOutPath "$TEMP"
  RMDir /r /REBOOTOK "$INSTDIR\data"
  Delete /REBOOTOK "$INSTDIR\KaokeServer.exe"
  Delete /REBOOTOK "$INSTDIR\KaokeDeployer.exe"
  Delete /REBOOTOK "$INSTDIR\KaokeSetup.exe"
  Delete /REBOOTOK "$INSTDIR\rime.dll"
  Delete /REBOOTOK "$INSTDIR\WinSparkle.dll"
  Delete /REBOOTOK "$INSTDIR\kaoke.dll"
  Delete /REBOOTOK "$INSTDIR\kaokex64.dll"
  Delete /REBOOTOK "$INSTDIR\kaokeARM.dll"
  Delete /REBOOTOK "$INSTDIR\kaokeARM64.dll"
  Delete /REBOOTOK "$INSTDIR\kaokeARM64X.dll"
  Delete /REBOOTOK "$INSTDIR\start_service.bat"
  Delete /REBOOTOK "$INSTDIR\stop_service.bat"
  Delete /REBOOTOK "$INSTDIR\KaokeTable.html"
  SetShellVarContext all
  Delete "$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk"
  RMDir "$SMPROGRAMS\Kaoke Typing"
  SetShellVarContext current
  Delete /REBOOTOK "$INSTDIR\uninstall.exe"
  RMDir /REBOOTOK "$INSTDIR"
  ${If} ${Silent}
  ${AndIf} ${RebootFlag}
    SetErrorLevel 3010
  ${EndIf}
SectionEnd
