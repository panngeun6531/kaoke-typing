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
    # Every numeric ID in resource.h: IDS_, IDC_, IDD_, IDI_, IDR_, ID_ ...
    pairs = re.findall(r"^#define (ID\w*)\s+(-?\d+)\s*$", resource, re.M)
    defines = dict(pairs)
    assert len(defines) == len(pairs), "an ID is defined twice"
    used = set(re.findall(r"\b(ID[CD]_KAOKE_\w+)\b", rc))
    assert used, "no Kaoke controls in the .rc"
    for name in used:
        assert name in defines, name
    kaoke = {k: v for k, v in defines.items() if "_KAOKE_" in k}
    assert len(kaoke) == 17
    # No Kaoke ID shares its value with any other ID, of any kind.
    values = [int(v) for v in defines.values()]
    for name, value in kaoke.items():
        assert values.count(int(value)) == 1, (name, value)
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
    # Only for the empty command line (tray Settings), by the pinned title,
    # and only a dialog of a KaokeDeployer.exe process (I1).
    assert fn.index("if (*lpCmdLine != L'\\0')") < fn.index("FindWindowExW(")
    assert re.search(r"::FindWindowExW\(NULL, window, NULL,\s*kaoke::settings::kSettingsTitle\)", fn)
    check = fn.index("if (!IsKaokeSettingsWindow(window))")
    assert check < fn.index("::ShowWindowAsync(window, SW_RESTORE)") < fn.index("::SetForegroundWindow(")
    assert "ShowWindow(window" not in fn.replace("ShowWindowAsync(window", "")
    match = body(dep, "static bool IsKaokeSettingsWindow(HWND window) {")
    assert 'wcscmp(name, L"#32770") != 0' in match
    assert "OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid)" in match
    assert "QueryFullProcessImageNameW(process, 0, image, &size)" in match
    assert '_wcsicmp(file, L"KaokeDeployer.exe") == 0' in match
    assert "::CloseHandle(process);" in match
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
    cancel = save.index("CancelComposition(::GetFocus());")
    focus = save.index("list_.SetFocus()")
    disable = save.index("EnableControls(false);")
    thread = save.index("worker_ = std::thread(&KaokeSettingsDialog::SaveThread")
    timer = save.index("SetTimer(kSaveTimer, kSaveTimerMs)")
    assert cancel < focus < disable < thread < timer
    ime = body(cpp, "void KaokeSettingsDialog::CancelComposition(HWND focus) {")
    assert "::ImmGetContext(hwnd)" in ime and "::ImmReleaseContext(hwnd, context)" in ime
    assert "::ImmNotifyIME(context, NI_COMPOSITIONSTR, CPS_CANCEL, 0)" in ime
    assert "IsChild(focus)" in ime
    proj = src("WeaselDeployer/WeaselDeployer.vcxproj")
    deps = re.findall(r"<AdditionalDependencies>([^<]*)</AdditionalDependencies>", proj)
    assert len(deps) == 4 and all("imm32.lib" in d for d in deps), deps
    assert re.search(r'add_links\([^)]*"imm32"', src("WeaselDeployer/xmake.lua"))
    # L4: the fallback timer ends the save the same way as kSaveDone.
    assert "FinishSave();" in body(cpp, "LRESULT KaokeSettingsDialog::OnTimer(")
    assert "FinishSave();" in body(cpp, "LRESULT KaokeSettingsDialog::OnSaveDone(")
    finish = body(cpp, "void KaokeSettingsDialog::FinishSave() {")
    assert finish.index("if (!saving_ || !save_done_.load())") < finish.index("worker_.join()")
    assert "KillTimer(kSaveTimer)" in finish and "EndShutdownBlock();" in finish
    # L3: no session end while a save runs.
    end = body(cpp, "LRESULT KaokeSettingsDialog::OnQueryEndSession(")
    assert end.index("if (!saving_) {") < end.index("::ShutdownBlockReasonCreate(") < end.rindex("return FALSE;")
    assert "::ShutdownBlockReasonDestroy(m_hWnd)" in body(cpp, "void KaokeSettingsDialog::EndShutdownBlock() {")
    assert "EndShutdownBlock();" in body(cpp, "LRESULT KaokeSettingsDialog::OnDestroy(")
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
    assert "EndDialog(IDOK)" in body(cpp, "void KaokeSettingsDialog::FinishSave() {")
    assert "MESSAGE_HANDLER(WM_QUERYENDSESSION, OnQueryEndSession)" in header
    assert "MESSAGE_HANDLER(WM_TIMER, OnTimer)" in header
    enable = body(cpp, "void KaokeSettingsDialog::EnableControls(bool on) {")
    assert "SC_CLOSE" in enable and "MF_GRAYED" in enable
    # R2: the refused parts stay disabled.
    assert "!state_.custom.refused" in enable and "phrases_.has_value()" in enable


def test_r11_no_command_line_actions_logs_or_programs(src):
    for rel in ("WeaselDeployer/KaokeSettingsDialog.cpp", "WeaselDeployer/KaokePhraseDialog.cpp",
                "WeaselDeployer/kaoke/KaokeSettingsModel.cpp", "WeaselDeployer/KaokeFonts.cpp"):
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
    assert "::ShellExecuteW(NULL, verb, path.c_str(), NULL," in shell
    table = body(cpp, "LRESULT KaokeSettingsDialog::OnTable(")
    assert 'OpenWithShell(shared_dir_.parent_path() / L"KaokeTable.html", L"open")' in table
    folder = body(cpp, "LRESULT KaokeSettingsDialog::OnOpenFolder(")
    # I2: only an existing folder, with the "explore" verb.
    assert folder.index("std::filesystem::is_directory(user_dir_, error)") < folder.index(
        'OpenWithShell(user_dir_, L"explore")')
    assert cpp.count("OpenWithShell(") == 3  # the definition and two calls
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


def test_m2_a_failed_load_still_explains_and_offers_the_folder(src):
    cpp = code(src("WeaselDeployer/KaokeSettingsDialog.cpp"))
    init = body(cpp, "LRESULT KaokeSettingsDialog::OnInitDialog(")
    assert "load_failed = true;" in init
    assert "ShowStatus(load_failed ? std::wstring(ks::kLoadFailedStatus)" in init
    assert "SetDlgItemText(IDC_KAOKE_STATUS, ks::kLoadFailedStatus);" in init
    assert "GetDlgItem(IDC_KAOKE_OPEN_FOLDER).ShowWindow(SW_SHOW);" in init
    assert "constexpr wchar_t kLoadFailedStatus[]" in src("WeaselDeployer/kaoke/KaokeSettingsModel.h")


def test_f1_short_word_box_has_no_ime_and_is_trimmed(src):
    cpp = code(src("WeaselDeployer/KaokePhraseDialog.cpp"))
    assert "#include <imm.h>" in cpp
    init = body(cpp, "LRESULT KaokePhraseDialog::OnInitDialog(")
    info = init.index("::GetComboBoxInfo(short_word_, &cbi)")
    assert init.index("cbi.cbSize = sizeof(cbi);") < info
    assert info < init.index("::ImmAssociateContextEx(cbi.hwndItem, NULL, 0);")
    assert init.index("short_word_.Attach(") < info
    short = body(cpp, "std::wstring KaokePhraseDialog::ShortWord() const {")
    assert "ks::TrimShortWord(TextOf(short_word_.m_hWnd))" in short
    # Every check and the saved text go through ShortWord(), never the raw box.
    assert cpp.count("TextOf(short_word_.m_hWnd)") == 1


def test_m6_closing_with_unsaved_changes_asks_first(src):
    cpp = code(src("WeaselDeployer/KaokeSettingsDialog.cpp"))
    for name in ("LRESULT KaokeSettingsDialog::OnClose(", "LRESULT KaokeSettingsDialog::OnCancel("):
        fn = body(cpp, name)
        assert fn.index("if (!saving_)") < fn.index("if (ConfirmDiscard())") < fn.index(
            "EndDialog(IDCANCEL)"), name
    ask = body(cpp, "bool KaokeSettingsDialog::ConfirmDiscard() {")
    assert ask.index("if (saving_)") < ask.index("return false;") < ask.index("HasUnsavedChanges(")
    assert "ks::HasUnsavedChanges(state_, SelectedMode(), phrases_)" in ask
    assert "style_pending_" not in ask  # a saved style is not an unsaved change
    assert "::MessageBoxW(m_hWnd, ks::kDiscardChanges, ks::kMessageTitle," in ask
    assert "MB_YESNO" in ask and "== IDYES" in ask and "kSettingsTitle" not in ask
    assert "bool ConfirmDiscard();" in code(src("WeaselDeployer/KaokeSettingsDialog.h"))
    header = src("WeaselDeployer/kaoke/KaokeSettingsModel.h")
    assert 'L"\u0e96\u0eb4\u0ec9\u0ea1\u0e81\u0eb2\u0e99\u0e9b\u0ec8\u0ebd\u0e99\u0ec1\u0e9b\u0e87\u0e9a\u0ecd? / Discard changes?"' in header


def test_m1_save_outcomes_keep_the_exit_codes(src):
    save = code(src("WeaselDeployer/kaoke/KaokeSave.h"))
    assert "kDeployBusyRestored," in save and "kRestoreFailed," in save
    actions = code(src("WeaselDeployer/kaoke/KaokeActions.cpp"))
    assert "return outcome == SaveOutcome::kSaved ? kExitDone : kExitFailed;" in actions
    model = code(src("WeaselDeployer/kaoke/KaokeSettingsModel.cpp"))
    assert "case SaveOutcome::kDeployBusyRestored:" in model
    assert "return SettingsSave::kDeployBusyRestored;" in model
    # The window still shows the folder when a file could not be put back.
    finish = body(code(src("WeaselDeployer/KaokeSettingsDialog.cpp")),
                  "void KaokeSettingsDialog::FinishSave() {")
    assert "if (result == ks::SettingsSave::kRestoreFailed) {" in finish


def test_fonts_lao_in_phetsarath_ot_english_in_times_new_roman(src):
    # Owner request: Lao runs in Phetsarath OT (else Saysettha OT, else
    # Leelawadee UI), the rest in Times New Roman (else Segoe UI).
    model_h = src("WeaselDeployer/kaoke/KaokeSettingsModel.h")
    assert re.search(r'kLaoFontChain\[\] = \{L"Phetsarath OT", L"Saysettha OT",\s*'
                     r'L"Leelawadee UI"\};', model_h)
    assert re.search(r'kLatinFontChain\[\] = \{L"Times New Roman",\s*L"Segoe UI"\};', model_h)
    for decl in ("std::vector<ScriptRun> SplitScriptRuns(std::wstring_view text);",
                 "std::wstring PickFont(const std::vector<std::wstring>& installed,",
                 "int ScaleFontHeight(int height, int reference_ink, int font_ink);",
                 "bool CanBreakBefore(std::wstring_view text, size_t i);"):
        assert decl in model_h, decl
    raw = src("WeaselDeployer/KaokeFonts.cpp")
    assert raw.startswith('#include "stdafx.h"')
    assert "#include <uxtheme.h>" in raw and "#include <vssym32.h>" in raw
    fonts = code(raw)
    # The installed fonts are looked up at run time.
    assert "::EnumFontFamiliesExW(" in fonts
    assert "ks::PickFont(installed, lao_chain)" in fonts
    assert "ks::PickFont(installed, latin_chain)" in fonts
    # Sizes from the dialog's own font (9 pt at its DPI); the Lao font scaled
    # so that its KO is as high as the dialog font's; one shared baseline.
    assert "WM_GETFONT" in fonts and "GetGlyphOutlineW(" in fonts
    assert "ks::ScaleFontHeight(base.lfHeight, reference_ink, lao_ink)" in fonts
    assert "MakeFont(base, latin_face, base.lfHeight)" in fonts
    assert "TA_BASELINE" in fonts
    # The visual-styles look is kept: theme parts and states, custom draw,
    # the theme's disabled colour, high contrast, focus cues.
    for needle in ("DrawThemeBackground(", "DrawThemeParentBackground(", "BP_PUSHBUTTON",
                   "BP_RADIOBUTTON", "BP_CHECKBOX", "BP_GROUPBOX", "HP_HEADERITEM",
                   "PBS_DEFAULTED", "PBS_DISABLED", "PBS_HOT", "PBS_PRESSED", "CDRF_SKIPDEFAULT",
                   "CDRF_NOTIFYSUBITEMDRAW", "TMT_TEXTCOLOR", "SPI_GETHIGHCONTRAST",
                   "UISF_HIDEFOCUS", "DrawFocusRect(", "COLOR_HIGHLIGHT", "SetWindowSubclass(",
                   "RemoveWindowSubclass("):
        assert needle in fonts, needle
    # No GDI leak: both fonts are deleted on Detach.
    detach = body(fonts, "void KaokeFonts::Detach() {")
    assert "::DeleteObject(lao_);" in detach and "::DeleteObject(latin_);" in detach
    # Nothing is installed, bundled or written to the registry.
    for rel in ("WeaselDeployer/KaokeFonts.cpp", "WeaselDeployer/KaokeFonts.h",
                "WeaselDeployer/KaokeSettingsDialog.cpp", "WeaselDeployer/KaokePhraseDialog.cpp",
                "WeaselDeployer/kaoke/KaokeSettingsModel.cpp"):
        text = code(src(rel))
        for bad in ("RegSetValue", "RegCreateKey", "RegOpenKey", "SHSetValue", "HKEY_",
                    "FontSubstitutes", "AddFontResource", "AddFontMemResourceEx",
                    "WriteProfileString", ".ttf", ".otf"):
            assert bad not in text, (rel, bad)
    # Both dialogs use the helper: fonts made in WM_INITDIALOG, buttons and
    # rows drawn in NM_CUSTOMDRAW, fonts deleted in WM_DESTROY.
    for name in ("KaokeSettingsDialog", "KaokePhraseDialog"):
        header = src(f"WeaselDeployer/{name}.h")
        cpp = code(src(f"WeaselDeployer/{name}.cpp"))
        assert '#include "KaokeFonts.h"' in header, name
        header = code(header)
        assert "KaokeFonts fonts_;" in header, name
        assert "NOTIFY_CODE_HANDLER(NM_CUSTOMDRAW, OnCustomDraw)" in header, name
        assert "MESSAGE_HANDLER(WM_DESTROY, OnDestroy)" in header, name
        assert "fonts_.Attach(m_hWnd);" in body(cpp, f"LRESULT {name}::OnInitDialog("), name
        assert "fonts_.Detach();" in body(cpp, f"LRESULT {name}::OnDestroy("), name
        assert "fonts_.OnCustomDraw(hdr, &result)" in body(cpp, f"LRESULT {name}::OnCustomDraw("), name
    # Title bars and message boxes stay Windows' own (system font).
    assert code(src("WeaselDeployer/KaokeSettingsDialog.cpp")).count("::MessageBoxW(") == 2
    # Built everywhere, with uxtheme linked in every configuration.
    proj = src("WeaselDeployer/WeaselDeployer.vcxproj")
    filters = src("WeaselDeployer/WeaselDeployer.vcxproj.filters")
    for name in ("KaokeFonts.cpp", "KaokeFonts.h"):
        assert f'Include="{name}"' in proj and f'Include="{name}"' in filters, name
    deps = re.findall(r"<AdditionalDependencies>([^<]*)</AdditionalDependencies>", proj)
    assert len(deps) == 4 and all("uxtheme.lib;" in d for d in deps), deps
    assert re.search(r'add_links\([^)]*"uxtheme"', src("WeaselDeployer/xmake.lua"))
    # The pure parts are unit-tested.
    main = src("test/TestKaokeSettings/main.cpp")
    run = main[main.index("int wmain("):]
    for name in ("test_window_script_runs", "test_window_break_before", "test_window_pick_font",
                 "test_window_scale_font_height"):
        assert f"  {name}();" in run, name
    assert 'SplitScriptRuns(L"ປຸ່ມເລືອກຄຳ / Select key")' in main
