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
`registry_rime` (`Software\Rime`), `appdata_rime` (`%AppData%\Rime`),
`uninstall_weasel` (`Uninstall\Weasel`), `chinese_name` (`小狼毫`), `mutex` (`Weasel*Mutex`), `server_mutex` (`(WEASEL)...`), `service_name` (`WeaselInputService`), `window_class` (`WeaselUIClass`), `code_name` (`#define WEASEL_CODE_NAME "Weasel"`), `display_name` (`L"Weasel"`), `run_value` (autostart `Run` value `Weasel*`, NSIS and `reg add /v` forms), `binary_dll` (`weasel[x64|ARM64X].dll/.ime`, `weasel$(Platform)`), `binary_exe` (`WeaselServer/Deployer/Setup.exe`), `wer_key` (`LocalDumps\WeaselServer`), `target_name` (`<TargetName>weasel`), `project_name` (`<ProjectName>Weasel`), and `langid`
(`0x0804` / `0x0404` and `"0804:{`-style profile strings, only in
`WeaselSetup/imesetup.cpp`, `WeaselTSF/Globals.h`, `WeaselTSF/Register.cpp`).

Scanned: `*.cpp *.h *.rc *.nsi *.bat *.ps1 *.js *.yaml *.vcxproj *.props *.template`. Skipped: any
`ctffunc.h`, and `librime/`, `boost/`, `test/` directories.

## Baseline (unmodified Weasel 0.17.4 fork)

`python tools/check_identity.py weasel` exits 1 with 295 findings:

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

Limit: the three exes get their file names from the vcxproj file/`$(ProjectName)`
(e.g. `WeaselServer.vcxproj`), which content patterns cannot see. Only
`WeaselSetup.vcxproj` sets `<ProjectName>` explicitly; Task 3 must rename the
project files (or add `<TargetName>`) and verify the built exe names.

Task 3 drives the non-language patterns to zero; Task 4 does the same for `langid`.

If the checker runs on a root containing `weasel.sln` and one of the `langid`
registration files is missing, it reports `[missing_file]` and exits 1, so a
renamed file cannot silently disable that check.
