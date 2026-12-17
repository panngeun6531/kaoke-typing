"""Static checks of installer/kaoke.nsi (the real compile is makensis in CI)."""
import re
from pathlib import Path

import pytest

import prepare_data

NSI = Path(__file__).resolve().parent.parent / "kaoke.nsi"
BINARIES = {"kaoke.dll", "kaokex64.dll", "kaokeARM.dll", "kaokeARM64.dll", "kaokeARM64X.dll",
            "KaokeServer.exe", "KaokeDeployer.exe", "KaokeSetup.exe", "rime.dll",
            "WinSparkle.dll", "start_service.bat", "stop_service.bat", "KaokeTable.html"}


@pytest.fixture(scope="module")
def code():
    """The script without comments."""
    lines = []
    for ln in NSI.read_text(encoding="utf-8-sig").splitlines():
        s = ln.strip()
        if s.startswith((";", "#")):
            continue
        lines.append(ln)
    return "\n".join(lines)


def section(code, name):
    m = re.search(r'^Section "' + re.escape(name) + r'".*?^SectionEnd', code, re.M | re.S)
    assert m, name
    return m.group(0)


def function(code, name):
    m = re.search(r"^Function " + re.escape(name) + r"\b.*?^FunctionEnd", code, re.M | re.S)
    assert m, name
    return m.group(0)


def test_identity(code):
    assert 'Name "Kaoke Typing ${PRODUCT_VERSION}"' in code
    assert 'OutFile "archives\\kaoke-typing-${PRODUCT_VERSION}-installer.exe"' in code
    assert "RequestExecutionLevel admin" in code
    assert '"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\KaokeTyping"' in code
    assert 'MUI_ICON "icons\\kaoke.ico"' in code


def test_never_touches_weasel(code):
    # Allowed: the build-output folder the files come from, and weasel.yaml
    # (RIME's config file name for the candidate window, shipped in data\).
    assert '!define BIN "..\\weasel\\output"' in code
    rest = code.replace('!define BIN "..\\weasel\\output"', "").replace("weasel.yaml", "")
    assert not re.search(r"weasel|小狼毫", rest, re.I)
    # No Rime folder or key (Software\Rime, %AppData%\Rime, $PROGRAMFILES\Rime);
    # rime.dll is fine.
    assert not re.search(r"\\Rime(?![\w.])", rest, re.I)


def test_ships_only_kaoke_binaries_and_no_ime(code):
    files = re.findall(r'^\s*File\s+(?:/\S+\s+)*"([^"]+)"', code, re.M)
    names = {Path(f.replace("\\", "/")).name for f in files}
    assert names - {"*"} <= BINARIES
    assert BINARIES <= names
    assert ".ime" not in code.lower()
    shipped = " ".join(re.findall(r"^\s*(?:File|CopyFiles)\b.*$", code, re.M)).lower()
    for banned in ("plum", "rime-install", "curl", "7z", "opencc", "preview",
                   "default.custom.yaml", "rime-work", "librime"):
        assert banned not in shipped, banned
    # makensis refuses to build if prepare_data's output has default.custom.yaml.
    assert re.search(r'!if /FileExists "\$\{DATA\}\\default.custom.yaml"\s+!error', code)


def test_data_comes_from_prepare_data_without_its_marker(code):
    assert '!define DATA "build\\data"' in code
    assert f'!define DATA_MARKER "{prepare_data.OUT_MARKER}"' in code
    assert re.search(r'^\s*File /r /x \$\{DATA_MARKER\} "\$\{DATA\}\\\*"', code, re.M)
    assert 'SetOutPath "$INSTDIR\\data"' in code


def test_fixed_install_dir_and_no_directory_page(code):
    assert "MUI_PAGE_DIRECTORY" not in code
    assert "InstallDirRegKey" not in code
    oninit = function(code, ".onInit")
    assert '"$PROGRAMFILES64\\KaokeTyping"' in oninit
    assert '"$PROGRAMFILES\\KaokeTyping"' in oninit
    # $INSTDIR is set unconditionally (no early exit that would keep /D=).
    assert "StrCmp" not in oninit and "Goto" not in oninit


SERVER_AS_DESKTOP_USER = 'Exec \'"$WINDIR\\explorer.exe" "$INSTDIR\\KaokeServer.exe"\''


def test_install_order_and_silent_paths(code):
    main = section(code, "Kaoke Typing")
    order = [main.index(s) for s in (
        "Call StopServer", "File ", "KaokeSetup.exe\" /account", "KaokeSetup.exe\" /s",
        "KaokeSetup.exe\" /i", "KaokeDeployer.exe\" /deploy", SERVER_AS_DESKTOP_USER)]
    assert order == sorted(order)
    # /s (no dialog, no message box) when silent, upgrading or not the desktop user.
    assert re.search(r"\$\{If\} \$\{Silent\}\s+\$\{OrIf\} \$Upgrade = 1\s+"
                     r"\$\{OrIf\} \$Account <> 0\s+ClearErrors\s+"
                     r"ExecWait '\"\$INSTDIR\\KaokeSetup.exe\" /s'", main)
    assert "/install" not in main  # KaokeDeployer /install opens the settings window


def test_upgrade_does_not_unregister_first(code):
    """I4/M5: an upgrade runs KaokeSetup /s only; /u would churn the language list."""
    main = section(code, "Kaoke Typing")
    assert "KaokeSetup.exe\" /u" not in main
    assert re.search(r'\$\{If\} \$\{FileExists\} "\$INSTDIR\\KaokeSetup.exe"\s+'
                     r"StrCpy \$Upgrade 1\s+\$\{EndIf\}", main)


def test_per_user_steps_only_for_the_desktop_user(code):
    """I1/I2: deploy only as the desktop user; the server starts un-elevated
    through explorer.exe, never directly from the elevated installer, and not
    at all without a desktop user (SYSTEM)."""
    main = section(code, "Kaoke Typing")
    assert re.search(r"ExecWait '\"\$INSTDIR\\KaokeSetup.exe\" /account' \$Account\s+"
                     r"\$\{If\} \$\{Errors\}\s+StrCpy \$Account 2", main)
    assert re.search(r"\$\{If\} \$Account = 0\s+ClearErrors\s+ExecWait '\"\$INSTDIR\\KaokeDeployer.exe\" "
                     r"/deploy'", main)
    assert re.search(r"\$\{If\} \$Account <> 2\s+" + re.escape(SERVER_AS_DESKTOP_USER), main)
    # No direct (elevated) start of the server anywhere in the installer.
    assert not re.search(r"^\s*Exec(?:Wait)?\s+'\"\$INSTDIR\\KaokeServer.exe\"'", code, re.M)
    assert len(re.findall(r"Exec\w*\s+'\"\$INSTDIR\\KaokeDeployer.exe\"", main)) == 1


def test_silent_reboot_exit_code(code):
    """M6: silent install/uninstall that needs a restart exits with 3010."""
    for name in ("Kaoke Typing", "Uninstall"):
        sec = section(code, name)
        assert re.search(r"\$\{If\} \$\{Silent\}\s+\$\{AndIf\} \$\{RebootFlag\}\s+"
                         r"SetErrorLevel 3010\s+\$\{EndIf\}\s+SectionEnd", sec), name


def test_uninstall_keeps_user_data(code):
    un = section(code, "Uninstall")
    order = [un.index(s) for s in ("Call un.StopServer", "KaokeSetup.exe\" /u")]
    assert order == sorted(order)
    assert "$APPDATA" not in code and "AppData" not in code
    assert 'DeleteRegKey HKLM "Software\\KaokeTyping"' in un
    assert 'DeleteRegKey HKLM "${REG_UNINST_KEY}"' in un
    assert "RMDir /r \"$INSTDIR\"" not in un  # only our own files and data dir


def test_uninstall_reports_setup_u_failure_and_continues(code):
    """FIELD-3: the /u exit code is checked (and a failure to run it), each
    failure is reported, and the uninstall still goes on to remove the files
    and the uninstall key (no Abort/Quit in between)."""
    un = section(code, "Uninstall")
    m = re.search(r"ClearErrors\s+ExecWait '\"\$INSTDIR\\KaokeSetup.exe\" /u' \$0\s+"
                  r"\$\{If\} \$\{Errors\}\s+DetailPrint \"WARNING:[^\"]*\"\s+"
                  r"\$\{ElseIf\} \$0 <> 0\s+DetailPrint \"WARNING:[^\"]*\$0[^\"]*\"\s+"
                  r"\$\{Else\}\s+DetailPrint \"[^\"]*\"\s+\$\{EndIf\}", un)
    assert m, "KaokeSetup.exe /u exit code is not handled"
    rest = un[m.end():]
    assert not re.search(r"^\s*(Abort|Quit)\b", rest, re.M)
    for later in ('DeleteRegKey HKLM "${REG_UNINST_KEY}"', 'Delete /REBOOTOK "$INSTDIR\\KaokeSetup.exe"',
                  'RMDir /REBOOTOK "$INSTDIR"'):
        assert later in rest, later


def test_stop_server_kills_only_kaoke_server(code):
    for name in ("StopServer", "un.StopServer"):
        assert name in code
    for m in re.findall(r"taskkill[^'\n]*", code, re.I):
        assert "/IM KaokeServer.exe" in m


def test_setup_failure_includes_exec_errors(code):
    """ExecWait sets the error flag (and leaves $0 unset) if KaokeSetup.exe cannot run."""
    main = section(code, "Kaoke Typing")
    setup = main.index("KaokeSetup.exe\" /s")
    clear = main.rfind("ClearErrors", 0, setup)
    assert clear != -1 and main[clear:setup].count("ExecWait") == 1  # only the /s one
    assert re.search(r"\$\{If\} \$\{Errors\}\s+\$\{OrIf\} \$0 != 0", main[setup:])


def test_reboot_flag_only_when_a_dll_was_in_use(code):
    """I5: no restart on every upgrade. The install sets the reboot flag only
    when KaokeSetup left a kaoke*.dll.old.* copy for the restart, the
    uninstall only when a kaoke*.dll* is left; 3010 follows the flag."""
    main = section(code, "Kaoke Typing")
    un = section(code, "Uninstall")
    # Never unconditionally, never tied to $Upgrade.
    assert not re.search(r"\$Upgrade = 1\s+SetRebootFlag", main)
    for sec, prefix, pattern in ((main, "", "kaoke*.dll.old.*"), (un, "un.", "kaoke*.dll*")):
        m = re.search(r'Push "' + re.escape(pattern) + r'"\s+Call ' + re.escape(prefix)
                      + r'FindKaokeSystemFile\s+Pop \$0\s+\$\{If\} \$0 != ""\s+'
                      r'DetailPrint "[^"]*\$0"\s+SetRebootFlag true\s+\$\{EndIf\}', sec)
        assert m, prefix + "FindKaokeSystemFile"
        assert len(re.findall(r"SetRebootFlag true", sec)) == 1
        # The check comes after KaokeSetup and before the 3010 exit code.
        setup = sec.index('KaokeSetup.exe" /s' if not prefix else 'KaokeSetup.exe" /u')
        assert setup < m.start() < sec.index("SetErrorLevel 3010")
    # The search looks in the real system folders (not redirected to SysWOW64).
    fm = re.search(r"^!macro FIND_KAOKE_SYSTEM_FILE un\s+Function \$\{un\}FindKaokeSystemFile\b"
                   r".*?^FunctionEnd\s+!macroend", code, re.M | re.S)
    assert fm, "FIND_KAOKE_SYSTEM_FILE"
    for prefix in ("", "un."):
        assert f'!insertmacro FIND_KAOKE_SYSTEM_FILE "{prefix}"' in code
    for fn in (fm.group(0),):
        order = [fn.index(s) for s in ("${DisableX64FSRedirection}", "_FIND_KAOKE_SYSTEM_FILE",
                                       "${EnableX64FSRedirection}")]
        assert order == sorted(order)
        for d in ("System32", "SysWOW64", "SysArm32"):
            assert '_FIND_KAOKE_SYSTEM_FILE "$WINDIR\\' + d + '"' in fn
    macro = re.search(r"^!macro _FIND_KAOKE_SYSTEM_FILE dir.*?^!macroend", code, re.M | re.S)
    assert macro and 'FindFirst $R0 $R1 "${dir}\\$R3"' in macro.group(0)
    assert "FindClose $R0" in macro.group(0)


LNK = r'$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk'


def test_table_page_and_shortcut_installed(code):
    sec = section(code, "Kaoke Typing")
    assert 'File "KaokeTable.html"' in sec
    i = sec.index("SetShellVarContext all")
    assert sec.index(f'CreateShortcut "{LNK}" "$INSTDIR\\KaokeTable.html"') > i
    assert sec.index("SetShellVarContext current", i) > sec.index("CreateShortcut")


def test_table_page_and_shortcut_removed(code):
    sec = section(code, "Uninstall")
    assert f'Delete "{LNK}"' in sec and 'RMDir "$SMPROGRAMS\\Kaoke Typing"' in sec
    assert 'Delete /REBOOTOK "$INSTDIR\\KaokeTable.html"' in sec
    assert sec.index("SetShellVarContext all") < sec.index(f'Delete "{LNK}"') < sec.index("SetShellVarContext current")
