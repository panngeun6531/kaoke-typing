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
| TSF DLLs (System32 / SysWOW64) | `kaoke.dll`, `kaokex64.dll`, `kaokeARM64X.dll` (replace `weasel.dll`, `weaselx64.dll`, `weaselARM64X.dll`) |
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
| `WEASEL_LOG_DIR` | `L"%TEMP%\\rime.kaoke"` | logs, TSF crash dumps, WER `DumpFolder`. Separate from Weasel's `%TEMP%\rime.weasel` because librime's log cleanup deletes `rime.weasel.*` files in that folder |
| `WEASEL_IPC_PIPE_NAME` | `L"KaokeTypingNamedPipe"` | full name `\\.\pipe\<user name>\KaokeTypingNamedPipe` |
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
  enabled, with no substitute HKL.
- `KaokeSetup.exe` registers the TSF DLL with `regsvr32`, enables the profile for
  `0x0454` and calls `InstallLayoutOrTip(L"0454:{CLSID}{PROFILE}", 0)`, which adds Lao to
  the user's language list. `/u` calls it with `ILOT_UNINSTALL`, removes the profile and
  unregisters the DLL.
- No legacy IMM32 IME: no `.ime` is copied to System32, no `Keyboard Layouts\E020xxxx`
  key or `Keyboard Layout\Preload` value is written.
- Command line: `/i` installs (options dialog on first run; skipped when HKCU
  `RimeUserDir` already exists), `/s` installs silently, `/u` uninstalls. `RimeUserDir`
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

Reviewed in Plan 2 Task 3 (security review item D7). Only the pipe *name* was
changed; the code below is upstream Weasel 0.17.4, unchanged.

### What the code does

- **Pipe name** (`include/WeaselIPC.h`, `GetPipeName()`):
  `\\.\pipe\<user name>\KaokeTypingNamedPipe`, where `<user name>` is
  `GetUserName()`: the account name only. No SID, no domain, no session id. The
  named-pipe namespace is machine-wide (not per session), so two sessions of the
  same account share one name, and two accounts with the same short name (for
  example a local and a domain `alice`) collide.
- **Creation** (`WeaselIPC/PipeChannel.cpp`, `PipeChannelBase::_ConnectServerPipe`,
  called in a loop by `PipeServer::Listen` in `WeaselIPCServer/WeaselServerImpl.cpp`):
  `CreateNamedPipe(name, PIPE_ACCESS_DUPLEX, PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_WAIT, PIPE_UNLIMITED_INSTANCES, ...)`.
  **No `FILE_FLAG_FIRST_PIPE_INSTANCE`** and no `PIPE_REJECT_REMOTE_CLIENTS`. Each
  loop iteration creates a new instance and blocks in `ConnectNamedPipe`; every
  error is caught and the loop retries at once.
- **Security descriptor** (`WeaselIPCServer/SecurityAttribute.cpp`):
  `S:(ML;;NW;;;LW)D:(A;;FA;;;SY)(A;;FA;;;WD)(A;;FA;;;AC)`, i.e. low mandatory
  label (low-integrity clients may write), and `FILE_ALL_ACCESS` for SYSTEM,
  **Everyone** and ALL APPLICATION PACKAGES; `bInheritHandle = TRUE`. The upstream
  comment says the low label and `AC` are for UWP apps and IE protected mode.
- **Single instance**: the server's mutex `(KAOKETYPING)...<user name>` has no
  `Global\` prefix, so it is per session, while the pipe name is not.

### Risk

`FILE_ALL_ACCESS` for Everyone includes `FILE_CREATE_PIPE_INSTANCE`. Another
account logged on to the same machine (fast user switching, RDP, terminal server)
can therefore:

1. connect to this user's server as a client and send it IPC commands; and
2. create extra server instances of the same pipe name and receive some of this
   user's IME client connections, i.e. their keystrokes. If it creates the name
   first (before this user's server starts), it owns the first instance and its
   DACL, and the real server, lacking `FILE_FLAG_FIRST_PIPE_INSTANCE`, either
   becomes an extra instance or fails, without noticing.

Without `PIPE_REJECT_REMOTE_CLIENTS` the pipe is also reachable over SMB by
authenticated remote users that the DACL admits (Everyone).

### Why it is not changed yet

`FILE_FLAG_FIRST_PIPE_INSTANCE` must be on the first `CreateNamedPipe` only.
`_ConnectServerPipe` is a shared base-class method with no notion of "first", and
`Listen` swallows every error and retries immediately, so adding the flag
mechanically would turn a squatted name into a 100% CPU loop. Doing it properly
needs new state and new error handling, which cannot be compiled or tested on the
machine Task 3 ran on.

### Recommended change (before the first public release; needs a build and a manual test with a UWP/low-integrity app)

1. **DACL**: replace `(A;;FA;;;WD)` with an ACE for the current user's SID
   (`OpenProcessToken` → `GetTokenInformation(TokenUser)` → `ConvertSidToStringSid`),
   keep `SY`, `AC` and the low-integrity label, and use `FILE_GENERIC_READ |
   FILE_GENERIC_WRITE` instead of `FA` for clients. AppContainer clients must pass
   both the user-SID check and the `AC` check, so other accounts' apps are still
   refused. Set `bInheritHandle = FALSE`.
2. **Server**: pass `FILE_FLAG_FIRST_PIPE_INSTANCE` on the first `CreateNamedPipe`
   (a member flag set after the first success), add `PIPE_REJECT_REMOTE_CLIENTS`
   to every instance, and if the first instance fails with `ERROR_ACCESS_DENIED`
   log it and stop the server instead of retrying.
3. **Client (TSF)**: after `CreateFile` succeeds, call
   `GetNamedPipeServerProcessId`, open that process, and check that its token
   user SID (and session id) equal the client's; otherwise disconnect. This is the
   only check that stops a squatter that got the name first.
4. **Name**: build the prefix from the user SID (and session id) instead of
   `GetUserName()`. `WEASEL_IPC_PIPE_NAME` (the frozen last component) does not
   change; the pipe name is runtime-only, so this can change in any release as
   long as the DLL and server of one release agree.
