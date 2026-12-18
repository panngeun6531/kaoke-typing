# Kaoke Typing identity

Kaoke Typing is a fork of Weasel 0.17.4 and must coexist with the real Weasel on
the same machine. Nothing below may be shared with Weasel, and the installer and
uninstaller must never touch Weasel's keys or folders (`Software\Rime`,
`Software\Rime\Weasel`, `%AppData%\Rime`, the `Weasel` uninstall key).

`tools/check_identity.py` enforces this by scanning the fork (and `installer/`)
for the legacy Weasel values.

## WARNING: never change these after the first release

The GUIDs and the registry/folder/pipe names below are baked into users'
registrations, learned user data and upgrade logic. Changing any of them after
the first public release orphans the old install (a second language entry,
lost user dictionary, an uninstaller that no longer finds its files). Decide
once, release, then freeze.

## Values

| Item | Value |
| --- | --- |
| Display name | Kaoke Typing |
| Code name | `KaokeTyping` |
| Language | Lao (lo-LA), LANGID `0x0454` = `MAKELANGID(LANG_LAO, SUBLANG_LAO_LAO)` |
| Registry | `Software\KaokeTyping` |
| User data | `%AppData%\KaokeTyping` |
| Install dir | `$PROGRAMFILES64\KaokeTyping` (x86: `$PROGRAMFILES\KaokeTyping`) |
| Uninstall key | `Software\Microsoft\Windows\CurrentVersion\Uninstall\KaokeTyping` |
| Named pipe | `KaokeTypingNamedPipe` |
| IPC window class | `KaokeTypingIPCWindow_1.0` |
| TSF DLLs in the system folders | x86 Windows: System32 `kaoke.dll` (x86). x64 Windows: System32 `kaoke.dll` (the x64 build, `kaokex64.dll` renamed) and SysWOW64 `kaoke.dll` (x86). ARM64 Windows: System32 `kaoke.dll` (the ARM64X redirector, `kaokeARM64X.dll` renamed), `kaokex64.dll` and `kaokeARM64.dll`, and SysArm32 `kaoke.dll` (ARM32, `kaokeARM.dll` renamed; only where ARM32 is still supported, before Windows 11 24H2). Weasel's are `weasel*.dll`, never touched. |
| Install marker | HKLM `Software\KaokeTyping` (32-bit view) `InstallId`: a GUID written by `KaokeSetup.exe` when the key has none; kept by upgrades, gone after uninstall |
| Per-user language-list marker | HKCU `Software\KaokeTyping` `LanguageListInstallId`: the `InstallId` for which `KaokeServer.exe` added Kaoke to this user's language list |
| Start menu folder | all-users `Kaoke Typing` (`$SMPROGRAMS\Kaoke Typing`) |
| Start menu shortcut | `Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk` (target `KaokeTable.html`; en dash, then Lao) |
| Executables | `KaokeServer.exe`, `KaokeDeployer.exe`, `KaokeSetup.exe` |
| WER LocalDumps key | `...\Windows Error Reporting\LocalDumps\KaokeServer.exe` |

### Where the fork uses them (Plan 2 Task 3)

All of these live in `weasel/include/WeaselConstants.h` and `weasel/include/WeaselIPC.h`;
code uses the macros, not copies of the strings, wherever the string is wide.

| Macro / name | Value | Notes |
| --- | --- | --- |
| `WEASEL_CODE_NAME` | `"KaokeTyping"` | RIME `distribution_code_name`, TSF description |
| `WEASEL_REG_KEY`, `RIME_REG_KEY` | `L"Software\\KaokeTyping"` | Both the same key. HKCU: `RimeUserDir`, `Language`, `ToggleImeOnOpenClose`, `UpdateChannel`. HKLM: `WeaselRoot`, `ServerExecutable` (value names kept from upstream; they are inside our own key) |
| `WEASEL_REG_KEY_WOW64` | `L"Software\\WOW6432Node\\KaokeTyping"` | HKLM key as 64-bit processes see it: `KaokeSetup.exe` is 32-bit, so its HKLM writes are redirected |
| (WinSparkle) | `HKCU\Software\KaokeTyping\Updates` | narrow string in `WeaselServerApp.cpp`, cannot use the wide macro |
| `WEASEL_DEFAULT_USER_DIR` | `L"%AppData%\\KaokeTyping"` | used when `RimeUserDir` is not set |
| `WEASEL_LOG_DIR` | `L"%TEMP%\\rime.kaoke"` | logs. Separate from Weasel's `%TEMP%\rime.weasel` because librime's log cleanup deletes `rime.weasel.*` files in that folder. No longer the WER `DumpFolder` (Pass B, L2): that HKLM value was the *installing* account's expanded `%TEMP%` (for a SYSTEM install `C:\Windows\Temp\rime.kaoke`, which any user can create first) and applied to every user. KaokeSetup now deletes it, so KaokeServer.exe dumps go to WER's per-user default `%LOCALAPPDATA%\CrashDumps` |
| `WEASEL_IPC_PIPE_NAME` | `L"KaokeTypingNamedPipe"` | full name `\\.\pipe\KaokeTypingNamedPipe_<user SID>_<session id>` (Task 8; see "IPC security") |
| `WEASEL_IPC_WINDOW` | `L"KaokeTypingIPCWindow_1.0"` | server window class and title |
| Deployer mutexes | `KaokeTypingDeployerMutex`, `KaokeTypingDeployerExclusiveMutex` | |
| Server single-instance mutex | `(KAOKETYPING)Furandōru-Sukāretto-<user name>` | |
| Service name | `KaokeTypingInputService` | `WeaselServer/WeaselService.h` |
| IMM32 UI window class | `KaokeTypingUIClass` | `WeaselIME` only; Task 4 dropped IMM32 registration, so it is never loaded |
| IMM32 IME files | `kaoke.ime`, `kaokex64.ime`, `kaokeARM64X.ime` | still built by the `WeaselIME` project and `build.bat` (until Task 7 trims the build), but `KaokeSetup.exe` no longer copies or registers them and the installer must not ship them |

## Binary names (how the build produces them)

- TSF / IME DLLs: `<TargetName>kaoke</TargetName>` / `kaoke$(Platform)` and the
  matching `<OutputFile>` in `WeaselTSF.vcxproj` and `WeaselIME.vcxproj`
  (`kaoke.dll`, `kaokex64.dll`, `kaokeARM64.dll`, `kaokeARM.dll`). The ARM64X
  forwarders in `arm64x_wrapper/*.def` forward to `kaokex64.dll` /
  `kaokeARM64.dll` and `arm64x_wrapper/build.bat` links `kaokeARM64X.dll`.
- Executables: one unconditional `<PropertyGroup><TargetName>KaokeServer</TargetName></PropertyGroup>`
  (resp. `KaokeDeployer`, `KaokeSetup`) right after the `UserMacros` group, and every
  `<Link><OutputFile>` changed from `$(ProjectName)` to `$(TargetName)` (the linker
  writes `OutputFile`, so `TargetName` alone is not enough). `WeaselSetup.vcxproj`'s
  explicit `<ProjectName>` is `KaokeSetup`; `RootNamespace` is `KaokeServer` /
  `KaokeDeployer`. The vcxproj files and the `.sln` keep their upstream names: renaming
  them would touch the solution, `.filters` files and every merge from upstream for no
  gain in the produced file names.
- Everything that refers to a binary by name was updated: `imesetup.cpp`
  (System32 copy/delete paths, `has_installed()`, `ServerExecutable`, WER key,
  `Ime File` value), `Register.cpp` (`\..\kaoke.dll` ARM64X redirector path),
  `WeaselServerApp.cpp` (launches `KaokeDeployer.exe`), `WeaselSetup.cpp`
  (restarts `KaokeServer.exe`, runs `KaokeDeployer.exe`), `.rc` version info
  (`OriginalFilename` / `InternalName`), `build.bat`,
  `get-rime.ps1`, `output/start_service.bat`, `output/stop_service.bat`.
- **The xmake build path (`xbuild.bat`, `*/xmake.lua`) is unsupported for Kaoke
  Typing** and left as upstream (it still produces `weasel*` / `Weasel*` binaries);
  CI and releases use `build.bat` (msbuild).

## GUIDs

Generated once with `uuid.uuid4()`. Each is given as the registry string and as
the C++ initializer to paste into `WeaselTSF/Globals.cpp`.

| Role (Globals.cpp symbol) | Registry string | C++ initializer |
| --- | --- | --- |
| Text service CLSID (`c_clsidTextService`) | `{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}` | `{0xbce10ca4, 0x3b61, 0x4005, {0x93, 0xf9, 0xb6, 0xc9, 0x72, 0xc7, 0xc6, 0x2e}}` |
| Language profile (`c_guidProfile`) | `{3B20938B-F624-47A1-B56B-490C9ADEAEB4}` | `{0x3b20938b, 0xf624, 0x47a1, {0xb5, 0x6b, 0x49, 0x0c, 0x9a, 0xde, 0xae, 0xb4}}` |
| Language bar button (`c_guidLangBarItemButton`) | `{2313F67F-14F7-4FA9-9397-21C8E6E8EDEB}` | `{0x2313f67f, 0x14f7, 0x4fa9, {0x93, 0x97, 0x21, 0xc8, 0xe6, 0xe8, 0xed, 0xeb}}` |
| Display attribute (`c_guidDisplayAttributeInput`) | `{322353DA-4A69-4998-8E41-AC0DF01B06BA}` | `{0x322353da, 0x4a69, 0x4998, {0x8e, 0x41, 0xac, 0x0d, 0xf0, 0x1b, 0x06, 0xba}}` |
| IME-mode preserved key (`GUID_IME_MODE_PRESERVED_KEY`) | `{AC5D8C6B-55B5-48D0-9901-7AE0604F27C6}` | `{0xac5d8c6b, 0x55b5, 0x48d0, {0x99, 0x01, 0x7a, 0xe0, 0x60, 0x4f, 0x27, 0xc6}}` |

The CLSID and profile GUID are also in `WeaselSetup/imesetup.cpp` (its own copies
of `c_clsidTextService` / `c_guidProfile` and the `PSZTITLE`
`InstallLayoutOrTip` string `0454:{BCE10CA4-...}{3B20938B-...}`).

## Language registration (Plan 2 Task 4)

- One TSF profile, Lao only: `TEXTSERVICE_LANGID` = `MAKELANGID(LANG_LAO, SUBLANG_LAO_LAO)`
  (`0x0454`) in `WeaselTSF/Globals.h` and `WeaselSetup/imesetup.cpp`. `RegisterProfiles` /
  `UnregisterProfiles` (`WeaselTSF/Register.cpp`) register/unregister only that profile,
  enabled.
- **Substitute keyboard layout: US (HKL `0x04090409`)** (fix wave, FIELD-1). Without one
  the TIP runs over the Lao language's default layout `00000454`, which puts Lao letters
  on the letter keys: on the user's machine `sabaidi` came out as the Lao layout's
  ຫັ້ຣກຣ with no candidates, and keys RIME does not eat (ascii mode) were typed in
  Lao too. `RegisterProfiles` passes US as `hklSubstitute` to
  `ITfInputProcessorProfileMgr::RegisterProfile` and sets it again with
  `ITfInputProcessorProfiles::SubstituteKeyboardLayout` (so a profile registered by an
  older build gets it on upgrade); it loads US for the call (`LoadKeyboardLayout(L"00000409",
  KLF_NOTELLSHELL)`) only if it is not loaded yet, and unloads it again. The substitute
  never costs the IME (follow-up N2): if `RegisterProfile` refuses it, the profile is
  registered once more without it, and the `SubstituteKeyboardLayout` call is best
  effort; both failures are logged with `OutputDebugString`. `KaokeSetup.exe` checks
  regsvr32's exit code, so a registration that still fails is an install failure.
  `UnregisterProfiles`
  clears the substitute, then removes the profile. As a second line,
  `ConvertKeyEvent` (`WeaselTSF/KeyEvent.cpp`) takes the character RIME gets from a fixed
  US-layout table instead of `ToUnicodeEx(..., NULL)` with the thread's layout, so RIME
  sees `a`-`z` even if Windows did not apply the substitute. (A US HKL passed to
  `ToUnicodeEx` only works if it is loaded in the session, otherwise the thread's layout
  is used silently; loading it from inside every app could add a "US" keyboard to the
  user's list.) Passthrough keys are typed by the app with the thread's layout, so they
  rely on the substitute; manual test 3 checks both.
- `KaokeSetup.exe` registers the TSF DLL with `regsvr32` and enables the profile for
  `0x0454` (machine-wide). It calls `InstallLayoutOrTip(L"0454:{CLSID}{PROFILE}", 0)`,
  which adds Lao to the *calling account's* language list, only when it runs as the
  user at the desktop (see "Per-user registration" below). `/u` calls it with
  `ILOT_UNINSTALL` (calling account only), removes the profile and unregisters the DLL.
  `/u` unregisters the 64-bit DLL with WOW64 file-system redirection off (32-bit
  `KaokeSetup.exe` used to run the 32-bit regsvr32 on the already deleted SysWOW64 copy,
  so the 64-bit registration stayed: FIELD-3), then deletes exactly
  `HKLM\SOFTWARE\Classes\CLSID\{CLSID}` and `HKLM\SOFTWARE\Microsoft\CTF\TIP\{CLSID}`
  in both registry views, and removes the DLLs even if unregistering failed (a file in
  use is renamed to `*.old.N` and deleted at restart; leftovers of earlier installs are
  removed). It exits 1 if anything failed; the uninstaller logs that and finishes.
  The entry string is `KAOKE_LANGUAGE_LIST_ENTRY` in `include/KaokeUser.h`.
- No legacy IMM32 IME: no `.ime` is copied to System32, no `Keyboard Layouts\E020xxxx`
  key or `Keyboard Layout\Preload` value is written.
- Command line: `/i` installs (options dialog on first run; skipped when HKCU
  `RimeUserDir` already exists), `/s` installs silently, `/u` uninstalls, `/account`
  only reports who runs it (exit code 0: the desktop user, 1: another account or cannot
  tell, 2: no desktop user, e.g. SYSTEM; used by the installer). `RimeUserDir`
  is the "options already chosen" marker, but it is not only written by the options
  dialog (`KaokeSetup.exe /i` or with no argument): `KaokeSetup.exe /userdir:<dir>` writes
  it too, so after that `/i` skips the dialog even on a first install. (The language-bar
  menu's "User folder" item only reads it; `/s` never writes it.) Upstream's `/t` (Traditional Chinese) is gone and the options dialog no
  longer has the Simplified/Traditional choice or the "Legacy IME" checkbox. The HKCU
  `Hant` value is no longer read or written.

Windows-defined TSF GUIDs in the same file (`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`,
`GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT`, `GUID_LBI_INPUTMODE`) are kept unchanged and
are not flagged.

`GUID_IME_MODE_PRESERVED_KEY` (`0BD899FC-...`) is treated as Weasel-owned: it is
not in the Windows SDK, it was added by Weasel itself (rime/weasel #263), and its
only use is inside an `#if 0` block. It is still replaced so the two IMEs cannot
ever share a preserved-key id.

## Per-user registration (fix wave, I1/I2)

The installer runs elevated, and the elevated account is not always the user at the
desktop: a silent deployment runs as SYSTEM, and a standard user's UAC prompt is
answered by another admin ("over-the-shoulder" elevation). The field test showed what
upstream's flow did then: the language list, the RIME deploy and a running
`KaokeServer.exe` all belonged to the admin, not to the user. So:

- **Elevated, the installer does only machine-wide work**: files, the TSF registration,
  HKLM values, the `Run` value. `KaokeSetup.exe /account` (`kaoke::ProcessAccount()` in
  `include/KaokeUser.h`) compares the process's token user with the user signed in to its
  session (`WTSUserName`/`WTSDomainName` vs `LookupAccountSid`): 0 the same (an admin
  elevating themselves), 1 another account (or it cannot tell), 2 no desktop user
  (LocalSystem/service accounts, or a session without a user such as session 0).
- **Language list**: `KaokeSetup.exe` calls `kaoke::RegisterLanguageListOnce()` (which
  checks `HKCU\Control Panel\International\User Profile`) only for 0; a confirmed absence
  fails the install. For 1 and 2, and when the marker below says this installation was
  already handled, the result is "cannot tell" (-1) and the install goes on.
  `KaokeServer.exe` calls the same function only when it runs as the desktop user (0;
  it still serves otherwise), on a worker thread after its pipe's first instance exists,
  so starting clients do not wait on it: if HKCU
  `LanguageListInstallId` differs from HKLM `InstallId` it calls `InstallLayoutOrTip`,
  and once the entry is confirmed in the list (or the list cannot be read) it writes the
  marker. **Once per user per installation**: if the user later removes Kaoke from the
  list on purpose it is not added back, not even by an upgrade (`KaokeSetup.exe /s`
  keeps `InstallId`); only a new installation after an uninstall (new `InstallId`) adds
  it again for each user. If the entry could not be added, the next server start tries
  again. Uninstall removes it from the uninstalling account's list only; other users'
  entries then point at a profile that no longer exists.
- **Deploy**: `KaokeDeployer.exe /deploy` writes into the user folder of the account that
  runs it, so the installer runs it only for 0. Otherwise `KaokeServer.exe`'s own
  maintenance deploys the user's folder at its first start (seen in the field test).
  Since Pass B (L1) an elevated `KaokeDeployer.exe` (the installer's and KaokeSetup's
  `/deploy`) never touches the user folder itself: it starts itself again, with the same
  arguments, un-elevated through the desktop shell and exits (see "Sessions, buffers
  and control commands (Pass B)" under "IPC security"). The installer's `ExecWait` therefore returns at once and the deploy
  runs alongside the server start.
- **Server**: the installer starts `KaokeServer.exe` with
  `Exec '"$WINDIR\explorer.exe" "$INSTDIR\KaokeServer.exe"'`: explorer.exe hands the file
  to the running shell, which starts it un-elevated with the shell's token, i.e. as the
  desktop user at medium integrity, also under over-the-shoulder elevation. For 2 it is
  not started; it starts at the next sign-in (HKLM `Run`) or when an app first uses
  Kaoke (`start_service.bat`). The installer's start and the `Run` value are plain starts:
  since FIELD-4 a plain start exits if a server already runs (the installer stopped every
  server first). `KaokeSetup.exe`'s "modify" restart runs `KaokeServer.exe /restart` as the
  desktop user (elevated, the server hands itself and `/restart` to the desktop shell, L1)
  and a plain explorer.exe start as another account (the `RimeUserDir` it wrote is that
  account's), and deploys only for 0. See "One server per session (FIELD-4)". `KaokeServer.exe` refuses to run as LocalSystem or a service account (checked by
  SID). Since Pass B it also exits when started in an AppContainer or below Medium (T7),
  and an elevated start hands itself to the desktop shell (L1).
- Upgrades run `KaokeSetup.exe /s` without `/u` first (I4): the DLLs in the system
  folders are replaced (a DLL in use is renamed to `*.old.N` and deleted at restart,
  `copy_file` in `imesetup.cpp`) and registered again, without taking Kaoke out of the
  language list and without the options dialog or message boxes.

## What the checker flags

Pattern names: `clsid`, `guid_profile`, `guid_langbar`, `guid_display_attr`,
`guid_ime_mode` (each in `{0x...}` struct form and dashed string form, any case
or whitespace), `pipe` (`WeaselNamedPipe`), `ipc_window` (`WeaselIPCWindow`),
`registry_rime` (`Software\Rime`, also `Software\WOW6432Node\Rime`), `appdata_rime` (`%AppData%\Rime`),
`uninstall_weasel` (`Uninstall\Weasel`), `chinese_name` (`小狼毫`), `mutex` (`Weasel*Mutex`), `server_mutex` (`(WEASEL)...`), `service_name` (`WeaselInputService`), `window_class` (`WeaselUIClass`), `code_name` (`#define WEASEL_CODE_NAME "Weasel"`), `display_name` (`L"Weasel"`), `run_value` (autostart `Run` value `Weasel*`, NSIS and `reg add /v` forms), `binary_dll` (`weasel[x64|ARM64|ARM64X|ARM].dll/.ime`, `weasel$(Platform)`), `binary_stem` (`L"weasel"`, `L"\\weasel"`, `L"weaselARM64X"`: the stems `imesetup.cpp` appends `.dll`/`.ime` to when it copies into System32), `binary_exe` (`WeaselServer/Deployer/Setup.exe`), `wer_key` (`LocalDumps\WeaselServer`), `log_dir` (`%TEMP%\rime.weasel`), `target_name` (`<TargetName>weasel`), `project_name` (`<ProjectName>Weasel`), `root_namespace` (`<RootNamespace>WeaselServer/Deployer/Setup`), `build_output` (see below), and `langid`
(Chinese LANGIDs `0x0804` / `0x0404` / `0x0C04` / `0x1004` / `0x1404` with any zero
padding (`0x804`, `0x00000804`), the same as decimal (`2052`, `1028`, `3076`, `4100`,
`5124`), the matching `"0804:{`-style profile strings, 8-digit HKL strings (`"00000804"`,
`"E0200804"`), and `LANG_CHINESE` / `LANG_CHINESE_SIMPLIFIED` / `LANG_CHINESE_TRADITIONAL` /
`SUBLANG_CHINESE_*`, only in `WeaselSetup/imesetup.cpp`, `WeaselTSF/Globals.h`,
`WeaselTSF/Register.cpp`, `WeaselTSF/LanguageBar.cpp` and `installer/kaoke.nsi`; Chinese
used for UI-language selection elsewhere, such as `include/WeaselUtility.h` or the `.rc`
`LANGUAGE` sections, is not flagged).

`build_output` is not a regex. For every `.vcxproj` the checker works out, per
`ProjectConfiguration`, the file the linker writes for `Application` and
`DynamicLibrary` projects: the last matching `<TargetName>` (default
`$(ProjectName)`, which is the explicit `<ProjectName>` or the file name), then
`<Link><OutputFile>` if set, expanding `$(ProjectName)`, `$(TargetName)`,
`$(Platform)`, `$(Configuration)` and `$(TargetExt)`. Any output starting with
`weasel` is a finding. This closes the old limitation that the exe names came
from the vcxproj file name, which content patterns cannot see. It only understands
`'$(Configuration)|$(Platform)'=='X|Y'` conditions; a vcxproj that is not valid
MSBuild XML is skipped by this check (it would not build either).

Scanned: `*.cpp *.h *.rc *.nsi *.bat *.ps1 *.js *.yaml *.vcxproj *.props *.template *.sln *.def *.lua`. Skipped: any
`ctffunc.h`, and `librime/`, `boost/`, `test/` directories.

### Allowlist and waivers

- `tools/identity_allow.txt` (`--allow-file`): one `<root dir name>/<path>` per
  line with a reason. It lists only upstream files Kaoke Typing never builds
  with or ships: the upstream installer (`weasel/output/install.nsi`, `install.bat`,
  `uninstall.bat`, `rime-install-config.bat`; Task 6 writes `installer/kaoke.nsi`,
  which is scanned) and the unsupported xmake build path (`weasel/xbuild.bat` and
  the five `xmake.lua` files that name binaries: WeaselTSF, WeaselIME, WeaselServer,
  WeaselDeployer, WeaselSetup). An entry whose file no longer exists prints a
  `stale` warning.
- No pattern is waived in CI. (`--skip-pattern langid` was a temporary waiver until
  Task 4 registered Lao; Task 4 removed it.)

CI (`.github/workflows/ci.yml`, job `identity`, blocking):
`python tools/check_identity.py weasel installer --allow-file tools/identity_allow.txt`.

## Baseline

Unmodified Weasel 0.17.4 fork, Task 2 checker: `python tools/check_identity.py weasel` exits 1 with 295 findings:

| Pattern | Count |
| --- | --- |
| `chinese_name` | 73 |
| `binary_exe` | 67 |
| `binary_dll` | 55 |
| `registry_rime` | 32 |
| `target_name` | 16 |
| `mutex` | 9 |
| `clsid` | 6 |
| `run_value` | 5 |
| `appdata_rime` | 5 |
| `uninstall_weasel` | 4 |
| `langid` | 4 |
| `guid_profile` | 4 |
| `wer_key` | 2 |
| `guid_langbar` | 2 |
| `guid_display_attr` | 2 |
| `window_class`, `service_name`, `server_mutex`, `project_name`, `pipe`, `ipc_window`, `guid_ime_mode`, `display_name`, `code_name` | 1 each |

The Task 3 checker finds 377 in the same unmodified tree (the extra ones:
`binary_dll` in `arm64x_wrapper/*.def` and `weaselARM.dll`, `build_output` 11,
`binary_stem` 6, `log_dir` 5, `registry_rime` WOW6432Node 4, `root_namespace` 2,
and 13 in `xmake.lua` once `*.lua` is scanned).

After Task 3 the fork has 126 findings without allowances: 104 in the four
allowlisted upstream installer files (101 with the Task 2 patterns), 18 in the
allowlisted xmake files (`xbuild.bat` 5, `xmake.lua` 13) and 4 `langid` in
`imesetup.cpp`. With
`--allow-file tools/identity_allow.txt --skip-pattern langid` it exits 0.

After Task 4 the 4 `langid` findings are gone (the Task 4 pattern finds 11 in the
Task 3 fork: 4 in `imesetup.cpp`, 5 `LANG_CHINESE` lines in `Globals.h`, 2 in
`LanguageBar.cpp`), and `--allow-file tools/identity_allow.txt` alone exits 0.

If the checker runs on a root containing `weasel.sln` and one of the `langid`
registration files is missing, it reports `[missing_file]` and exits 1, so a
renamed file cannot silently disable that check.

## IPC security

Reviewed in Plan 2 Task 3 (security review item D7) and **fixed in Plan 2
Task 8**. Typed text goes over this pipe, between the TSF DLL loaded in every
app (client) and `KaokeServer.exe` (server). The spec's anti-goal is that
typed text never leaves the machine and never reaches anyone else.

### What upstream Weasel 0.17.4 did (and Kaoke did until Task 8)

- Name `\\.\pipe\<user name>\KaokeTypingNamedPipe` (`GetUserName()` only: no
  SID, no domain, no session). The named-pipe namespace is machine-wide, so
  two accounts with the same short name, or two sessions of one account,
  shared a name.
- `S:(ML;;NW;;;LW)D:(A;;FA;;;SY)(A;;FA;;;WD)(A;;FA;;;AC)`: `FILE_ALL_ACCESS`
  for **Everyone**, `bInheritHandle = TRUE`, no `FILE_FLAG_FIRST_PIPE_INSTANCE`,
  no `PIPE_REJECT_REMOTE_CLIENTS`, and the client used whatever pipe had the
  name.
- So another account on the machine (fast user switching, RDP, terminal
  server) could create the name before this user's server, or add instances
  to it (Everyone had `FILE_CREATE_PIPE_INSTANCE`), and receive this user's IME
  connections, i.e. keystrokes. Remote users the DACL admitted could also
  reach it over SMB.

### What the fork does now (Task 8)

Code: `weasel/include/WeaselIPC.h` (name and token helpers),
`weasel/WeaselIPCServer/SecurityAttribute.cpp` (descriptor),
`weasel/WeaselIPC/PipeChannel.cpp` (create and connect),
`weasel/WeaselIPCServer/WeaselServerImpl.cpp` (`PipeServer`, `ServerImpl::Start`).
Every process that talks to the server (the TSF DLL, `KaokeServer.exe /q`
and its restart check, `KaokeDeployer.exe`, the service) goes through
`weasel::Client` → `PipeChannel`, so they all get the same name and checks.

- **Name**: `\\.\pipe\KaokeTypingNamedPipe_<user SID>_<session id>`, e.g.
  `\\.\pipe\KaokeTypingNamedPipe_S-1-5-21-1111111111-2222222222-3333333333-1001_1`.
  Both parts come from the process token (`OpenProcessToken(TOKEN_QUERY)`,
  `TokenUser`, `TokenSessionId`), which every process can read about itself,
  AppContainer and low-integrity ones included. At most about 225 characters
  (the pipe-name limit is 256). If the token cannot be read the name is empty
  and nothing connects or listens.
- **Descriptor** (built at run time):
  `O:<user SID>S:(ML;;NW;;;LW)D:(A;;FA;;;SY)(A;;FA;;;<user SID>)(A;;0x12018b;;;AC)`,
  `bInheritHandle = FALSE`. Only SYSTEM and this user match an ACE; `AC` (ALL
  APPLICATION PACKAGES) is the AppContainer half of the access check, so this
  user's Store/UWP apps can connect but other accounts' apps cannot (they fail
  the user half). The low label lets low-integrity clients write.
  `AC` gets only `0x12018B` = `FILE_GENERIC_READ | FILE_WRITE_DATA |
  FILE_WRITE_ATTRIBUTES` (Task 8 fix round 1; it was `FA`). An AppContainer
  token gets the intersection of the user and `AC` grants, so Store apps can
  open the pipe as clients but cannot add server instances (`FILE_APPEND_DATA`
  = `FILE_CREATE_PIPE_INSTANCE` is missing). The user ACE keeps `FA`:
  KaokeServer needs `FILE_CREATE_PIPE_INSTANCE` for every instance after the
  first. If the
  descriptor cannot be built, `_CreateServerPipe` refuses to create the pipe
  (it never falls back to the default descriptor, which lets Everyone read).
- **Explicit owner**: `O:<user SID>`. An elevated `KaokeServer.exe` would
  otherwise get BUILTIN\Administrators as default owner. Since the fix wave the
  installer starts the server un-elevated (see "Per-user registration"), and since
  Pass B (L1) an elevated start (e.g. `start_service.bat` from an elevated app)
  hands itself to the desktop shell, so a server is elevated only when the whole
  desktop is (UAC off, or an elevated Explorer). The token's user SID can always
  be assigned as owner, elevated or not.
- **Server**: every instance has `PIPE_REJECT_REMOTE_CLIENTS`. `ServerImpl::Start`
  creates the first instance with `FILE_FLAG_FIRST_PIPE_INSTANCE` before
  creating its window; if that fails (`ERROR_ACCESS_DENIED`: the name already
  exists) it makes the single check described under **Restart** below, and
  otherwise writes a line with `OutputDebugString` and does not serve
  (`Start` returns 0, `KaokeServer.exe` exits; no retry loop). Later instances
  do not use the flag. `PipeServer::Listen` creates the next instance *before*
  handing a connected one to its thread, and resets (rather than closes) an
  instance whose client went away, so the server always holds an instance and
  the name never becomes free while it runs. If a later instance fails with
  `ERROR_ACCESS_DENIED` even after the server restored the pipe's DACL (M3
  below), or its owner is not this user, the server stops.
- **Restart** (Task 8 fix round 1): every app that used the IME keeps its
  client handle until its next write, and a pipe name lives until every handle
  of it is closed. So after `KaokeServer.exe /q`, an update or a crash, the
  name usually still exists with no server instance, and the new server's
  `FILE_FLAG_FIRST_PIPE_INSTANCE` create fails with `ERROR_ACCESS_DENIED`. The
  server then tries **exactly one** ordinary `CreateNamedPipe` with its own
  security attributes and keeps that instance only if the pipe's owner is this
  user and its DACL is, ACE for ACE, the DACL the server would have set
  (`PipeChannelBase::_PipeDaclIsOurs`); otherwise it closes it and does not
  serve, as before. Apps holding stale handles reconnect on their next write.
- **Client**: `CreateFile` asks for exactly `FILE_GENERIC_READ |
  FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES` (= `0x12018B`, the `AC` grant):
  `ReadFile`, `READ_CONTROL` for the owner check, `WriteFile` /
  `FlushFileBuffers`, and `SetNamedPipeHandleState`. No `GENERIC_WRITE`, so no
  `FILE_APPEND_DATA`. It uses `SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION`
  (the server can identify the client but not impersonate it). Then:
  1. *Primary check*: the pipe's owner (`GetSecurityInfo(SE_KERNEL_OBJECT,
     OWNER_SECURITY_INFORMATION)`) must equal the client's `TokenUser` SID
     (`EqualSid`). Another account cannot set this user's SID as the owner
     of a pipe it creates (that needs `SeRestorePrivilege`, i.e. an
     administrator), and all instances of a pipe share the first instance's
     descriptor, so a name created first by another account fails here.
     Reading the owner needs only `READ_CONTROL` on the client's own handle,
     which works for AppContainer and low-integrity clients.
  2. *Server process check*: `GetNamedPipeServerProcessId` →
     `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` → `OpenProcessToken`.
     The server token's `TokenUser` must equal the client's, its
     `TokenIntegrityLevel` must be at least Medium, and it must not be an
     AppContainer token (`TokenIsAppContainer`). KaokeServer runs at Medium:
     started at sign-in, un-elevated by the installer, or handed to the shell
     when started elevated (L1); a sandboxed start exits at once (T7). Since
     Pass B (M3) only **sandboxed clients** (AppContainer or below Medium, i.e.
     `weasel::CurrentProcessSandboxState() == 1`) treat "cannot inspect"
     (no server PID, `OpenProcess` or `OpenProcessToken` failed, a token query
     failed) as "no information" and accept: they usually cannot open the server
     process. A Medium or High client can always open its own user's Medium
     KaokeServer and read its token, so for it any such failure is evidence of
     another account's process and the server is **rejected**. A client whose
     own level cannot be read counts as not sandboxed. Consequence: a Medium app
     does not use a server that runs elevated (only possible when the whole
     desktop is elevated, where Medium apps are rare).

  If a check fails, or the owner cannot be read, the client closes the handle
  and does not use the server (fail closed: the IME does nothing in that app).
  Each IPC call (`PipeChannel::Connect()` or `Transact()`) has **one wait
  budget of about 5 s** (`kWaitBudgetMs`) for connecting, shared by the first
  connect and the single reconnect after a failed write (fix wave, M1; before,
  a call could wait three times 5 s). Upstream waited forever, so a squatted,
  always-busy name could hang apps. No server at all fails at once. The read
  of the reply is not bounded: a server that accepts a request but never
  answers still blocks the app (only this user's own server can be there).
- **Write retry** (fix wave, C1): if a write fails (e.g. the server
  restarted), the client closes its handle, reconnects within the same budget
  and retries on the *new* handle, or gives up with an error. Before, it
  retried on the old handle after closing it, which could write key data to
  an unrelated object that had reused the handle value. The server writes
  each reply on the connection's own instance and never reconnects (it used
  to connect to its own pipe as a client when a client went away).
- **Handle ownership and callbacks** (FIELD-2): the old retry is not
  theoretical. On the field machine the Start menu's `SearchHost.exe`, an
  AppContainer process with strict handle checking, died with
  `STATUS_INVALID_HANDLE` (`0xC0000008`, then `0xC000041D` because it was
  raised inside a TSF key-event callback) after an install stopped the server
  it was connected to. The minidump shows the a290acb client's retry writing
  to the handle it had just closed. Now `hpipe` has one owner:
  `_ClosePipe`/`_FinalizePipe` reset it before closing, never close
  `INVALID_HANDLE_VALUE` (the process pseudo handle) or `NULL`, clients never
  call `DisconnectNamedPipe`, and a failed reply read drops the connection.
  Only the TSF thread uses the client: the worker that starts
  `start_service.bat` no longer reconnects on the TSF object, and holds a DLL
  reference until it exits. Every TSF/COM entry point, the candidate window's
  procedure and its timers catch all C++ exceptions and fail safe (a key
  sink reports the key as not eaten, so the app types it). The DLL no longer
  installs a process-wide unhandled-exception filter in its host.

### Sessions, buffers and control commands (Pass B)

The end-of-plan security review (H1, M1, M2) found that the server side of the
IPC, inherited from upstream, trusted every client equally. The DACL admits this
user's AppContainer and low-integrity code on purpose (Store apps must type), so
that code could read and drive other apps' compositions. Code:
`weasel/WeaselIPCServer/WeaselServerImpl.cpp`, `weasel/RimeWithWeasel/RimeWithWeasel.cpp`.

- **Per-connection buffers (M1).** Upstream read every request body into the
  channel's one shared 64 KB buffer without the API lock, while another thread
  built its reply in the same buffer: one client could overwrite another
  client's reply (text injected into another app) or blank it. Now each
  connection thread (`PipeServer::_ProcessPipeThread`) reads its requests into
  its own zeroed buffer (`PipeChannelBase::_ReceiveMessage` touches no member)
  and writes its replies from its own buffer. Only the request handler runs
  under `g_api_mutex`; `ReadFile`/`WriteFile` do not, so a client that stops
  reading its replies cannot block the others. The wire format is unchanged
  (12-byte request header + optional body; 4-byte reply code + optional body,
  zero padded to 64 KB).
- **Sessions belong to their connection (H1).** Each connection gets an id. The
  server records which connection created each RIME session
  (`m_session_owner`, under `g_api_mutex`). Every request that names a session
  in `lParam` (ECHO, END_SESSION, key events, focus in/out, input position,
  commit/clear, candidate selection/highlight, page change, and
  ENABLE/DISABLE_ASCII with a session) must name one of the asking
  connection's own sessions; otherwise the reply is 0 with no body and nothing
  is looked up. So ECHO tells a client only about its own sessions. A
  connection's sessions are ended when it goes away; one connection holds at
  most 8 live sessions (a client uses one). Session ids are random 32-bit
  values from `BCryptGenRandom` (never 0, never a live id), not upstream's
  "server PID shifted + 1, + 2, ...", and `RimeWithWeasel` looks them up with
  `find()`, so unknown ids never create map entries.
- **Control commands (M2).** After the first message of a connection the server
  reads the client's token as the pipe captured it at connect time
  (`ImpersonateNamedPipeClient` → `OpenThreadToken(OpenAsSelf)` →
  `RevertToSelf`; the process ends if reverting fails), which is not fooled by
  PID reuse. Whether a Medium server can read the captured token of an
  **elevated** client is not proven: that token's security follows the
  client's own token, and manual test 13E step 5 checks it on Windows 10 and
  11. If it cannot, the read fails and control commands from elevated apps are
  refused like those of any unreadable token: the language bar's Deploy,
  Settings and Quit do nothing in elevated apps, and the installer's `/quit`
  is followed by `taskkill /F` (the installer log shows which). Typing is not
  affected. `ERROR_ACCESS_DENIED` is deliberately not read as "elevated or
  SYSTEM": a sandboxed client can make its captured token unreadable on
  purpose (it may connect while impersonating a duplicate of its own token
  that carries a DACL of its choice). The server logs every failed read with
  `OutputDebugString`. `SHUTDOWN_SERVER`,
  `START/END_MAINTENANCE` and every `TRAY_COMMAND` (quit, deploy, settings,
  dictionary, sync, update check, folders, URLs; ENABLE/DISABLE_ASCII without a
  session) are refused unless that token is Medium or higher and not an
  AppContainer; a token that cannot be read means refused. Any client may still
  switch ascii mode on its **own** session. So the IME's language-bar menu
  items other than the ascii switch do nothing in Store and low-integrity apps.
- **Pipe DACL re-checked and restored (M3, Pass B follow-up).** When the server
  takes the name it records the pipe's owner SID and DACL. At every accepted
  connection, and before it creates each new instance, it reads them again. If
  the DACL changed, it sets the recorded one again with `SetSecurityInfo`
  through an instance it holds (every instance is created with `WRITE_DAC`, a
  right that a later DACL cannot take away), logs that (`KaokeServer.log` and
  `OutputDebugString`), closes the connection that was accepted while the DACL
  was changed (this user's apps reconnect), and serves on. It exits only if
  restoring fails, or if the owner changed: since FIELD-4 no instance asks for
  `WRITE_OWNER`, because `CreateNamedPipe` of every instance after the first
  fails with `ERROR_ACCESS_DENIED` when it does (whatever the DACL grants), so
  each server stopped at its first client; only elevated code of the user or
  an administrator can make another SID the owner. After a transient failure, when it holds no instance, a new
  instance with another owner or DACL may belong to someone else's pipe, so it
  is never "restored": the server stops, as before. Same-user code can rewrite
  the DACL (the owner has `WRITE_DAC`), e.g. to let another account add
  instances or to take away this user's `FILE_CREATE_PIPE_INSTANCE`. This is
  detection with repair, not prevention: until the next connect or new
  instance the changed DACL applies, and instances another account created in
  that time stay until they close.
- **Client reply parser (L4).** The client passes the parser only the reply
  bytes it received (0 without a body; upstream passed the whole buffer, which
  could still hold its own request), `ctx.preedit.cursor` needs three fields
  (upstream read `vec[2]` after checking for two), the candidate list is read
  into a copy and made consistent (at most 100 candidates, as many comments
  and labels as candidates, `highlighted` inside the list), and a bad
  serialized reply is logged, not shown in a message box inside the host app.
  Since the Pass B follow-up (m7) the client reads serialized replies with
  `BoundedWiarchive` (`WeaselIPC/Deserializer.h`), boost's `text_wiarchive`
  with limits: a value longer than 32K characters, a list (candidates,
  comments, labels, text attributes) of more than 100 items, or a string
  longer than the reply itself is refused before anything is allocated.
  boost reserves a vector's count and resizes a string to its length before
  reading them, so a reply of a few bytes from a rogue server used to be able
  to make the host app allocate gigabytes.
- **Elevation and integrity of the server (T7, L1).** `include/KaokeElevation.h`.
  `KaokeServer.exe` handles `/ascii` and `/q` (client-only) first. Then, if it
  runs in an AppContainer or below Medium (or its token cannot be read), it
  exits with 0 before the restart of a running server, the single-instance
  mutex and the pipe (T7): a low-integrity app's `start_service.bat` used to
  start a Low server that Medium and High clients reject and that held the
  mutex and the name for the whole session. The TSF DLL no longer runs
  `start_service.bat` from an AppContainer or low-integrity app at all: those
  apps use the server started at sign-in (HKLM `Run`) or by any desktop app.
  If it runs elevated through UAC (`TokenElevationTypeFull`) and the desktop
  shell runs as the same user un-elevated, it starts itself again with the
  same command line through the shell (`Shell.Application.ShellExecute` of the
  running Explorer, found through `IShellWindows`; without arguments the
  installer's `explorer.exe "<exe>"` hand-off is the fallback) and exits (L1).
  It serves elevated only if the shell itself runs elevated as this user (the
  whole desktop is elevated; also UAC off, where tokens are not split). With
  another account's shell (over-the-shoulder elevation in another user's
  session) or no shell it does not serve: that account's elevated apps get no
  Kaoke. Before, the elevated server loaded the user's YAML and any Lua
  (librime-lua is in `rime.dll`) at High integrity. **Loop guard (m3):** the
  start through the shell gets `/kaoke-handed-off` as its last argument, which
  the started process cuts off before it reads its arguments. A process that
  has it and is still elevated (the exe has "Run this program as an
  administrator" in its compatibility settings, `RUNASADMIN`) logs why and
  exits instead of handing off again, so there is at most one hand-off and one
  UAC prompt. The `explorer.exe` fallback cannot pass the marker, so it is not
  used when Explorer itself started the elevated process.
- **Deployer elevation (L1).** `KaokeDeployer.exe` makes the same hand-off first
  thing, before it creates or reads the user folder; if it cannot, it exits 1
  without touching it. After a hand-off it exits 2 at once (m6): the deploy
  runs in the un-elevated process, after the caller has gone on, so the
  installer logs it as handed off and asynchronous, not as a result. This replaces checking the folder for junctions: a check
  races with the Medium code that controls the folder, and hard links to files
  are not reparse points.
- **Script paths (L3).** `start_service.bat` and `stop_service.bat` run
  `"%~dp0KaokeServer.exe"`, not a bare `KaokeServer.exe` that cmd.exe could find
  on `PATH` (e.g. a planted copy in `%LOCALAPPDATA%\Microsoft\WindowsApps`).
- **`RimeUserDir`** is read with `RegGetValueW(RRF_RT_REG_SZ)`, which always
  NUL-terminates (a `MAX_PATH`-character value used to be read past its end).
- **Updates in dev builds (L5).** Verified against the WinSparkle 0.9.4 source:
  `win_sparkle_init()` never reads the EdDSA key; the key is used only after a
  download, so the placeholder fails closed (bad base64) but only after
  downloading the feed's installer, with an error window. With no key at all
  WinSparkle accepts unsigned updates. KaokeServer now configures and starts
  WinSparkle only when the `EdDSAPub` resource is a non-empty key other than
  the placeholder; otherwise update checks (tray menu, `/update`) do nothing.

### One server per session (FIELD-4)

**What happened (field test 4, build 0.1.0.49).** After a reboot no
`KaokeServer.exe` survived: 96 servers in a few minutes, two or three per
second, each RIME log 5603 bytes and ending at `loading config file
...\build\weasel.yaml` (the last line RIME writes at a normal start, so the
logs could not show why the servers ended). A server started by hand with
no other start running served for 90 s. Cause, in the upstream code:

- every `KaokeServer.exe` start `Connect()`ed to the running server and
  sent it `SHUTDOWN_SERVER` ("restart if already running",
  `WeaselServer.cpp`); the single-instance mutex was taken only later, in
  `ServerImpl::Start`, after RIME's setup;
- every app's IME (`WeaselTSF::_EnsureServerConnected`) runs
  `start_service.bat` (a plain start) after six failed connection checks,
  with no back-off and whatever the server is doing;
- so each launch shut down the server that was starting or had just
  started, the shut-down server's clients failed and launched again, and
  the cycle kept itself going while anyone typed.

**Second cause, found by the CI test of the fix (KaokeServer.log).** Every
server logged `RIME initialized; serving.` and, at its first client
connection, `another process holds the IPC pipe name. Stopping. (error 5)`.
The listener creates the next pipe instance when a client connects, and
since the Pass B follow-up (m1) every instance asked for `WRITE_OWNER`;
`CreateNamedPipe` of any instance after the first fails with
`ERROR_ACCESS_DENIED` when it asks for `WRITE_OWNER` (reproduced with the
exact SDDL and flags; `WRITE_DAC` alone works). So each server stopped at its
first client, its clients launched `start_service.bat`, and with the restart
above no server ever served. The same failure refused joining a pipe name
left by a previous server, which FIELD TEST 3 saw. Instances now ask for
`WRITE_DAC` only (see "Pipe DACL re-checked and restored").

**What the fork does now.**

- `KaokeServer.exe` takes the single-instance mutex (name in
  `weasel::ServerInstanceMutexName()`, `include/WeaselIPC.h`; unchanged from
  earlier builds) right after the service-account, T7 and L1 checks, before
  RIME, the pipe and the UI, and holds it until it exits.
- **A plain start** (no arguments: the HKLM `Run` value at sign-in,
  `start_service.bat`, the installer's explorer.exe start) **exits** if the
  mutex exists. It never asks a running server to quit.
- **`KaokeServer.exe /restart`** asks the running server to quit (from a
  thread, every 500 ms, so a server that does not answer cannot hold it),
  waits until the mutex is free (at most 15 s) and serves in its place. It
  is used by the language bar's "Rerun service" and by `KaokeSetup.exe`'s
  restart as the desktop user. `/quit` (`stop_service.bat`, the installer)
  only asks the running server to quit.
- **The IME** (`LaunchStartServiceAsync`, `WeaselTSF.cpp`) starts nothing
  while the mutex exists (a server is starting, initializing or serving): the
  next key press connects again, and keys pass through to the app until it
  does. It launches `start_service.bat` at most once per 10 s per process,
  and never from a sandboxed app (T7).
- **While RIME initializes** the pipe's first instance already exists
  (`ServerImpl::Start` runs before `RimeWithWeaselHandler::Initialize`): a
  client that connects then waits for its reply until the listener runs; a
  client that finds the pipe busy waits within its 5 s budget; a client that
  finds no pipe yet fails at once and its key passes through. None of them
  starts another server.

**Where the logs explain a server's end.** `%TEMP%\rime.kaoke\KaokeServer.log`
(renamed to `KaokeServer.log.old` past 512 KB), next to RIME's
`rime.weasel.*.log` files. One line per event: `<local time> pid <pid>
INFO|WARNING <what>`, e.g. `starting, version ...`, `RIME initialized;
serving.`, `another KaokeServer of this user is already running ...; this
plain start exits.`, `/restart: asking the running KaokeServer to quit.`,
`shutdown requested over the IPC pipe by pid <n> (<exe>); stopping.`, `Quit
chosen in the tray or language-bar menu.`, the pipe server's errors (e.g.
`another process holds the IPC pipe name. Not serving.`), `stopped serving`,
`exiting (code <n>).` Weasel's `LOG()` is compiled out
(`WEASEL_ENABLE_LOGGING` is not defined) and `rime.dll` does not export
glog, so these lines cannot go into RIME's glog files. Processes that must
not write into a folder Medium code controls only send them to
`OutputDebugString` (DebugView): an elevated start before its L1 hand-off,
a service account, and a sandboxed start (T7). A server's pid is the last
number in its RIME log's name, so the two files can be matched.

### Why the session id is in the name

The pipe namespace is machine-wide, not per session. When one account is
logged on in two sessions at once (Windows Server / Remote Desktop Services
with "Restrict each user to a single session" off), each session runs its own
`KaokeServer.exe` (the single-instance mutex has no `Global\` prefix, so it is
per session). With a SID-only name the second server would fail
`FILE_FLAG_FIRST_PIPE_INSTANCE` and stop, and that session's apps would
connect to the first session's server: candidate window on the other
session's desktop, text typed into the wrong session. This is the same user,
so not a leak to anyone else, but it breaks typing; the session id gives each
session its own pipe.

The session id comes from `GetTokenInformation(TokenSessionId)` on the
process's own token, not `ProcessIdToSessionId`: the latter opens the process
by id (`PROCESS_QUERY_LIMITED_INFORMATION`), which is an extra access check
that an AppContainer process may or may not pass, while the token query
needs only the `TOKEN_QUERY` handle already opened for `TokenUser`. The
session id is not a security boundary (the owner check is); it only keeps
sessions apart.

Kaoke has never been released, so the name change needs no compatibility
handling. The TSF DLL and `KaokeServer.exe` of one build must agree on it,
which they do because both call `GetPipeName()`.

### What is still possible

- **An administrator** can do anything (take ownership, set any owner with
  `SeRestorePrivilege`, inject into processes); out of scope.
- **Denial of service through the single-instance mutex (FIELD-4)**: code
  running as this user in this session can create the mutex name before the
  server starts; every plain start then exits (logged as "already running")
  and `/restart` gives up after 15 s. The IME stops working for this user;
  nothing reaches that code. Earlier builds had the same check, in
  `ServerImpl::Start`.
- **Denial of service by another account**: it can create the name while
  this user's `KaokeServer.exe` is not running (e.g. before it starts at
  sign-in). The server then refuses to serve (the one ordinary-instance try
  fails or finds a foreign owner or DACL) and every client refuses that pipe:
  the IME stops working for this user, but no text reaches the squatter.
- **This user's own compromised low-integrity code (accepted residual,
  re-judged in Pass B)**. A low-integrity process of this user (not an
  AppContainer) has this user's SID, so the user ACE (`FA`) applies to it, and
  the low label (`NW` at Low) does not stop it from writing. It can therefore:
  1. *add server instances* to the running pipe, or *create the first
     instance* while KaokeServer is not running (before it starts at sign-in,
     or after the user quit it or it crashed). The pipe's owner is then this
     user, so the owner check passes. Medium and elevated clients open the
     low-integrity process and reject it through check 2. **AppContainer
     clients (Store apps) usually cannot open it, so they get no information
     and accept it**: keystrokes typed in Store apps could reach that process.
     Since Pass B it can no longer *end* a running server to make that
     moment: `SHUTDOWN_SERVER`, the tray Quit and maintenance are refused from
     low-integrity and AppContainer clients (M2); it cannot open the Medium
     server process to end it; and since the Pass B follow-up, taking this
     user's `FILE_CREATE_PIPE_INSTANCE` out of the DACL no longer stops the
     server either (it restores the DACL before each new instance). It can
     still use the moments it does not make: before the server starts at
     sign-in, or after the user quit it or it crashed.
  2. *rewrite the DACL*: the owner's implicit `WRITE_DAC` (and the user ACE's
     `FA`) lets it open the pipe with `WRITE_DAC` and, for example, grant
     another account `FILE_CREATE_PIPE_INSTANCE`. That account's instances
     still show this user as owner, so the owner check passes. Since Pass B
     Medium and elevated clients **reject** them (they cannot open another
     account's process, and for them that is a mismatch: M3). KaokeServer
     restores its DACL at its next accepted connection or new
     instance and serves on; it used to exit, which left the name to such
     instances for the rest of the session. Instances the other account
     created before the restore stay until they close, and AppContainer
     clients still get no information and accept them, so Store-app
     keystrokes could reach the other account.

  What remains accepted after Pass B: **Store-app (AppContainer) keystrokes can
  reach an active low-integrity process of this user, or another account that
  such a process granted instance rights to.** It needs a same-user
  low-integrity foothold with an unrestricted user SID (Chromium renderers are
  Untrusted with restricted tokens and cannot even write to the pipe), and,
  for the first case, a moment when KaokeServer is not running. Medium and
  elevated apps are not exposed. AppContainer code itself cannot read other
  apps' sessions any more (H1), cannot stop the server (M2), and cannot add
  instances (the `AC` ACE lacks `FILE_CREATE_PIPE_INSTANCE`). Possible later
  hardening, not done: give ALL APPLICATION PACKAGES
  `PROCESS_QUERY_LIMITED_INFORMATION` on the server process and `TOKEN_QUERY`
  on its token, so AppContainer clients could run check 2 too (needs testing on
  Windows 10 and 11).

  Why the descriptor cannot separate these: a DACL tells principals apart by
  SID, and the low-integrity process has the same user SID as KaokeServer,
  which needs `FILE_CREATE_PIPE_INSTANCE` (and, as owner, implicitly has
  `WRITE_DAC`). Only the mandatory label sees integrity, and it only
  distinguishes read from write: raising the label to Medium (or `NW` above
  Low) would also block low-integrity clients from `WriteFile` and
  `SetNamedPipeHandleState`, and they must keep typing. An `OWNER RIGHTS`
  ACE would not help either, because the user ACE grants the same rights.
  AppContainer code *is* separable (the `AC` ACE), which is why `AC` lost
  `FILE_CREATE_PIPE_INSTANCE`; an AppContainer that somehow created the first
  instance is also rejected by check 2 where the client can open it. Code
  already running as this user at low integrity can also attack this user
  in other ways; Task 8 fix round 1 **accepted** this residual (controller
  ruling) and keeps the `LW` label so AppContainer and low-integrity clients
  keep working.
- **Upgrade from a dev build older than Task 8 fix round 1**: if apps still
  hold handles to the old server's pipe, its old DACL (`AC` with `FA`) does
  not match, so the new server does not join it and stays down until those
  apps close or the user signs out. This only affects unreleased dev builds.
- **Manual tests** (`docs/testing/manual-install-test.md` sections 3, 8, 9,
  10, 11 and 13) are what prove that UWP/Store apps, low-integrity apps and
  elevated apps still work, that an elevated start hands the server to the
  shell, that a restart works while apps hold the IME, that apps typing at the
  same time never see each other's text, and that a second account is
  refused; CI only compiles (and `installer/tests/test_fork_security_pass_b.py`
  pins the Pass B source shapes).

Until Task 8 is done and those manual tests pass, no `v*` tag and no GitHub
Release may be created (`docs/release/update-signing.md`).

## What the shipped rime.dll contains (fix wave, I3)

The pinned librime 1.13.1 release assets (`rime-1c23358-Windows-msvc-x64.7z` and
`-x86.7z`, SHA-256 in `tools/get_librime.ps1` and `build-installer.yml`; tag `1.13.1` =
commit `1c23358`) are built with three plugins **statically linked into `rime.dll`**:
librime-lua (hchunhui, `e3912a4`), librime-octagram (lotem, `dfcc151`) and librime-predict
(rime, `920bd41`), as the archive's `version-info.txt` says. Checked on the x64 `rime.dll`
(2026-12-16) with `rime_get_api()->find_module()`: `lua`, `octagram` and `predict` are
found (a made-up name is not), and the DLL contains Lua 5.4.7 (`"Lua 5.4.7"`,
`"Copyright (C) 1994-2024 Lua.org, PUC-Rio"`, `lua_translator`, `lua_processor`). The
x86 archive could not be unpacked locally (no 7-Zip on the dev machine); the CI "Get
librime" step, added for this, prints each archive's `version-info.txt` and the Lua
version in each `rime.dll`: run 49732825363 shows the same three plugins and
`Lua 5.4.7` with `lua_translator` for both x86 and x64.

Kaoke's schema uses none of the plugins, and Lua code only runs if a schema in the
user's folder asks for `lua_*` components. They still ship, so their licences are in
`installer/third_party/` (NOTICE.txt), together with what librime itself links in
(yaml-cpp, leveldb, glog, marisa-trie, OpenCC with darts-clone and RapidJSON, Boost) and
what `WinSparkle.dll` contains (wxWidgets, Expat, OpenSSL's libcrypto, ed25519).
