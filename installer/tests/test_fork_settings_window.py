"""Static checks of the Kaoke settings window in the weasel fork (plan 4,
Task 6): the dialog resources and their pinned labels, the R7 single
instance, the save thread (R1, R6), privacy (R11) and absolute paths (R10).

Nothing in the fork compiles locally (CI builds it), so these pin source
shapes; the logic itself is unit-tested in weasel/test/TestKaokeSettings.
KAOKE_WEASEL_DIR may point at another checkout of the fork.
"""
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WEASEL = Path(os.environ.get("KAOKE_WEASEL_DIR") or ROOT / "weasel")
DEPLOYER = WEASEL / "WeaselDeployer"

TITLE = "Kaoke Typing \u2013 \u0e95\u0eb1\u0ec9\u0e87\u0e84\u0ec8\u0eb2"
# Task 6 brief, verbatim (native review pending).
SETTINGS_LABELS = [
    "ປຸ່ມເລືອກຄຳ / Select key",
    "Space",
    "Enter",
    "ທັງສອງ / Both",
    "ເພີ່ມ / Add",
    "ແກ້ໄຂ / Edit",
    "ລຶບ / Delete",
    "ຕາຕະລາງ ພະຍັນຊະນະ ແລະ ຕົວສະກົດ",
    "ຮູບແບບ / Style…",
    "ບັນທຶກ / Save",
    "ຍົກເລີກ / Cancel",
    "ເປີດໂຟນເດີ / Open folder",
]
PHRASE_LABELS = [
    "ຄຳເຕັມ / Full word",
    "ຄຳຫຍໍ້ / Short word",
    "ເຕີມອັດຕະໂນມັດ / Auto-fill",
]


def code(text):
    """`text` without // and /* */ comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def body(text, signature):
    """From `signature` to the first line that is only "}"."""
    assert signature in text, signature
    i = text.index(signature)
    m = re.compile(r"^}\r?$", re.M).search(text, i)
    assert m, signature
    return text[i:m.end()]


@pytest.fixture(scope="module")
def src():
    if not (WEASEL / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")

    def read(rel):
        return (WEASEL / rel).read_text(encoding="utf-8-sig")

    return read


@pytest.fixture(scope="module")
def rc():
    if not (WEASEL / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")
    raw = (DEPLOYER / "WeaselDeployer.rc").read_bytes()
    assert raw[:2] == b"\xff\xfe", "WeaselDeployer.rc must stay UTF-16 LE with a BOM"
    text = raw[2:].decode("utf-16-le")
    assert "\n" not in text.replace("\r\n", ""), "WeaselDeployer.rc must keep CRLF"
    return text


def dialog(rc_text, name):
    m = re.search(r"^" + name + r" DIALOGEX .*?^END\r?$", rc_text, re.M | re.S)
    assert m, name
    return m.group(0)


def captions(block):
    return re.findall(r'"((?:[^"]|"")*)"', block)


def test_dialogs_are_language_neutral_with_a_lao_font(rc):
    neutral = rc.index("LANGUAGE LANG_NEUTRAL, SUBLANG_NEUTRAL")
    for name in ("IDD_KAOKE_SETTINGS", "IDD_KAOKE_PHRASE"):
        block = dialog(rc, name)
        assert rc.index(block) > neutral, name
        assert rc.count(name + " DIALOGEX") == 1, name
        assert 'FONT 9, "Leelawadee UI"' in block, name
        assert "DS_SETFONT" in block and "DS_FIXEDSYS" not in block, name


def test_settings_labels_are_verbatim(rc, src):
    block = dialog(rc, "IDD_KAOKE_SETTINGS")
    texts = captions(block)
    for label in SETTINGS_LABELS:
        assert label in texts, label
    assert re.search(r'^CAPTION "' + re.escape(TITLE) + r'"\r?$', block, re.M)
    # GDI buttons do not draw colour emoji: no book emoji anywhere.
    assert "\U0001F4D6" not in rc
    model = src("WeaselDeployer/kaoke/KaokeSettingsModel.h")
    assert f'constexpr wchar_t kSettingsTitle[] = L"{TITLE}";' in model
    # The status line and the Open folder button (hidden until needed).
    assert re.search(r'PUSHBUTTON\s+"ເປີດໂຟນເດີ / Open folder",IDC_KAOKE_OPEN_FOLDER,'
                     r"[\d,]+,NOT WS_VISIBLE", block)
    assert re.search(r"LTEXT\s+\"\",IDC_KAOKE_STATUS,[\d,]+,SS_NOPREFIX", block)
    # Radios: one group, the list view starts the next one.
    assert re.search(r'"Space",IDC_KAOKE_KEY_SPACE,"Button",BS_AUTORADIOBUTTON \| WS_GROUP', block)
    assert re.search(r'IDC_KAOKE_PHRASES,"SysListView32",LVS_REPORT \| LVS_SINGLESEL[^,]*WS_GROUP', block)
    assert re.search(r'DEFPUSHBUTTON\s+"ບັນທຶກ / Save",IDOK,', block)
    assert re.search(r'PUSHBUTTON\s+"ຍົກເລີກ / Cancel",IDCANCEL,', block)


def test_phrase_dialog_labels(rc, src):
    block = dialog(rc, "IDD_KAOKE_PHRASE")
    texts = captions(block)
    for label in PHRASE_LABELS:
        assert label in texts, label
    assert re.search(r"COMBOBOX\s+IDC_KAOKE_SHORT,[\d,]+,CBS_DROPDOWN\b", block)
    assert re.search(r'"ເຕີມອັດຕະໂນມັດ / Auto-fill",IDC_KAOKE_AUTOFILL,"Button",BS_AUTOCHECKBOX', block)
    # Its caption is not the settings title (R7 finds that one).
    caption = re.search(r'^CAPTION "([^"]*)"', block, re.M).group(1)
    assert caption != TITLE
    model = src("WeaselDeployer/kaoke/KaokeSettingsModel.h")
    assert 'kColumnShortWord[] = L"ຄຳຫຍໍ້ / Short word";' in model
    assert 'kColumnFullWord[] = L"ຄຳເຕັມ / Full word";' in model


def test_control_ids_are_defined_once(rc, src):
    resource = src("WeaselDeployer/resource.h")
    defines = dict(re.findall(r"^#define (I[DC]\w*)\s+(-?\d+)", resource, re.M))
    used = set(re.findall(r"\b(ID[CD]_KAOKE_\w+)\b", rc))
    assert used, "no Kaoke controls in the .rc"
    for name in used:
        assert name in defines, name
    kaoke = {k: v for k, v in defines.items() if "_KAOKE_" in k}
    values = [v for k, v in defines.items() if k.startswith(("IDC_", "IDD_", "IDI_", "IDR_"))
              and k != "IDC_STATIC1"]
    for name, value in kaoke.items():
        assert values.count(value) == 1, (name, value)
    # Every control the dialogs use in code exists.
    for rel in ("WeaselDeployer/KaokeSettingsDialog.cpp", "WeaselDeployer/KaokeSettingsDialog.h",
                "WeaselDeployer/KaokePhraseDialog.cpp", "WeaselDeployer/KaokePhraseDialog.h"):
        for name in set(re.findall(r"\b(ID[CD]_KAOKE_\w+)\b", src(rel))):
            assert name in kaoke, (rel, name)


def test_r7_second_settings_start_brings_the_window_to_front(src):
    dep = code(src("WeaselDeployer/WeaselDeployer.cpp"))
    branch = dep[dep.index("} else if (GetLastError() == ERROR_ALREADY_EXISTS) {"):
                 dep.index("ret = Run(lpCmdLine);")]
    assert "ret = ShowOpenSettingsWindow(lpCmdLine) ? 0 : 1;" in branch
    fn = body(dep, "static bool ShowOpenSettingsWindow(LPCTSTR lpCmdLine) {")
    # Only for the empty command line (tray Settings), by the pinned title.
    assert fn.index("if (*lpCmdLine != L'\\0')") < fn.index("FindWindowW(")
    assert "::FindWindowW(NULL, kaoke::settings::kSettingsTitle)" in fn
    assert fn.index("::ShowWindow(window, SW_RESTORE)") < fn.index("::SetForegroundWindow(")
    dialog_cpp = code(src("WeaselDeployer/KaokeSettingsDialog.cpp"))
    init = body(dialog_cpp, "LRESULT KaokeSettingsDialog::OnInitDialog(")
    assert "SetWindowText(ks::kSettingsTitle);" in init
    # Message boxes use another caption, so FindWindow cannot hit them.
    assert "ks::kMessageTitle" in dialog_cpp
    assert dialog_cpp.count("kSettingsTitle") == 1


def test_run_false_opens_the_window_and_install_keeps_first_run(src):
    conf = code(src("WeaselDeployer/Configurator.cpp"))
    run = body(conf, "int Configurator::Run(bool installing) {")
    window = run[:run.index('find_module("levers")')]
    assert "if (!installing) {" in window and "ShowKaokeSettings(&reconfigured)" in window
    # The /install path: the first-run dialogs, as before.
    first_run = run[run.index('find_module("levers")'):]
    for line in ("installing && !api->is_first_run((RimeCustomSettings*)switcher_settings);",
                 "installing && !api->is_first_run(ui_style_settings.settings());",
                 "configure_switcher(api, switcher_settings, &reconfigured)) &&",
                 "configure_ui(api, &ui_style_settings, &reconfigured));",
                 "if (installing || reconfigured) {",
                 "return UpdateWorkspace(reconfigured);"):
        assert line in first_run, line
    show = body(conf, "bool Configurator::ShowKaokeSettings(bool* style_pending) {")
    assert "KaokeSettingsDialog dialog(this);" in show and "dialog.DoModal()" in show
    style = body(conf, "bool Configurator::ConfigureStyle() {")
    assert "configure_ui(api, &ui_style_settings, &reconfigured);" in style


def test_r1_r6_save_runs_on_a_thread_in_this_process(src):
    cpp = code(src("WeaselDeployer/KaokeSettingsDialog.cpp"))
    save = body(cpp, "LRESULT KaokeSettingsDialog::OnSave(")
    # R6: the focus leaves any text box, then every control is disabled,
    # then the thread starts.
    focus = save.index("list_.SetFocus()")
    disable = save.index("EnableControls(false);")
    thread = save.index("worker_ = std::thread(&KaokeSettingsDialog::SaveThread")
    assert focus < disable < thread
    # The thread: SaveSettings with DeployAndVerify, then PostMessage only.
    worker = body(cpp, "void KaokeSettingsDialog::SaveThread(")
    assert "ks::SaveSettings(state, mode, phrases, deploy)" in worker
    assert "configurator->DeployAndVerify()" in worker
    assert "::PostMessageW(hwnd, kSaveDone," in worker
    for call in ("SendMessage", "SetWindowText", "SetDlgItemText", "EnableWindow",
                 "MessageBox", "GetDlgItem", "EndDialog", "list_", "m_hWnd"):
        assert call not in worker, call
    header = code(src("WeaselDeployer/KaokeSettingsDialog.h"))
    assert "static constexpr UINT kSaveDone = WM_APP + 1;" in header
    assert "MESSAGE_HANDLER(kSaveDone, OnSaveDone)" in header
    # Closing while a save runs is not possible, and the thread is joined.
    for name in ("LRESULT KaokeSettingsDialog::OnClose(", "LRESULT KaokeSettingsDialog::OnCancel("):
        fn = body(cpp, name)
        assert "if (!saving_)" in fn and "EndDialog(IDCANCEL)" in fn, name
    assert "worker_.join()" in body(cpp, "KaokeSettingsDialog::~KaokeSettingsDialog() {")
    assert "worker_.join()" in body(cpp, "LRESULT KaokeSettingsDialog::OnDestroy(")
    done = body(cpp, "LRESULT KaokeSettingsDialog::OnSaveDone(")
    assert done.index("if (!saving_ || !save_done_.load())") < done.index("worker_.join()")
    assert "EndDialog(IDOK)" in done
    enable = body(cpp, "void KaokeSettingsDialog::EnableControls(bool on) {")
    assert "SC_CLOSE" in enable and "MF_GRAYED" in enable
    # R2: the refused parts stay disabled.
    assert "!state_.custom.refused" in enable and "phrases_.has_value()" in enable


def test_r11_no_command_line_actions_logs_or_programs(src):
    for rel in ("WeaselDeployer/KaokeSettingsDialog.cpp", "WeaselDeployer/KaokePhraseDialog.cpp",
                "WeaselDeployer/kaoke/KaokeSettingsModel.cpp"):
        s = code(src(rel))
        for bad in ("/kaoke-", "RunSettingsAction", "CreateProcess", "WinExec", "system(",
                    "LOG(", "DLOG(", "OutputDebugString", "printf", "std::cout", "std::wcout",
                    "fopen", "ofstream", "http", "Internet", "WinHttp", "URLDownload"):
            assert bad not in s, (rel, bad)


def test_r10_shell_opens_only_absolute_install_and_user_paths(src):
    cpp = code(src("WeaselDeployer/KaokeSettingsDialog.cpp"))
    assert cpp.count("ShellExecuteW(") == 1
    shell = body(cpp, "void KaokeSettingsDialog::OpenWithShell(")
    assert shell.index("if (!path.is_absolute())") < shell.index("ShellExecuteW(")
    assert '::ShellExecuteW(NULL, L"open", path.c_str(), NULL,' in shell
    table = body(cpp, "LRESULT KaokeSettingsDialog::OnTable(")
    assert 'OpenWithShell(shared_dir_.parent_path() / L"KaokeTable.html")' in table
    assert "OpenWithShell(user_dir_)" in body(cpp, "LRESULT KaokeSettingsDialog::OnOpenFolder(")
    init = body(cpp, "LRESULT KaokeSettingsDialog::OnInitDialog(")
    assert "user_dir_ = WeaselUserDataPath();" in init
    assert "shared_dir_ = WeaselSharedDataPath();" in init
    dicts = body(cpp, "void KaokeSettingsDialog::LoadDictionaries() {")
    assert "shared_dir_ / ks::kDictYaml" in dicts and "shared_dir_ / ks::kAbbrevDictYaml" in dicts


def test_new_files_are_built_and_tested(src):
    proj = src("WeaselDeployer/WeaselDeployer.vcxproj")
    filters = src("WeaselDeployer/WeaselDeployer.vcxproj.filters")
    for name in ("KaokeSettingsDialog.cpp", "KaokePhraseDialog.cpp", "kaoke\\KaokeSettingsModel.cpp",
                 "KaokeSettingsDialog.h", "KaokePhraseDialog.h", "kaoke\\KaokeSettingsModel.h"):
        assert f'Include="{name}"' in proj, name
        assert f'Include="{name}"' in filters, name
    # The model is pure C++ (no precompiled header), like the other kaoke/ files.
    assert re.search(r'<ClCompile Include="kaoke\\KaokeSettingsModel.cpp">\s*'
                     r"<PrecompiledHeader>NotUsing</PrecompiledHeader>", proj)
    for rel in ("WeaselDeployer/KaokeSettingsDialog.cpp", "WeaselDeployer/KaokePhraseDialog.cpp"):
        assert src(rel).startswith('#include "stdafx.h"'), rel
    model = code(src("WeaselDeployer/kaoke/KaokeSettingsModel.cpp")
                 + src("WeaselDeployer/kaoke/KaokeSettingsModel.h"))
    for bad in ("stdafx.h", "<windows.h>", "<atl", "rime_api"):
        assert bad not in model, bad
    test = src("test/TestKaokeSettings/TestKaokeSettings.vcxproj")
    assert "..\\..\\WeaselDeployer\\kaoke\\KaokeSettingsModel.cpp" in test
    main = src("test/TestKaokeSettings/main.cpp")
    defined = set(re.findall(r"^static void (test_window_\w+)\(\)", main, re.M))
    assert len(defined) >= 7
    run = main[main.index("int wmain("):]
    for name in defined:
        assert f"  {name}();" in run, name
