"""Static checks of the weasel fork and the installer for the Pass B
follow-up (.superpowers/sdd/2026-12-14-plan2-weasel-fork-and-installer/
pass-b-review.md, the seven Minor findings and concern 1):

m2  a client token that cannot be read stays refused (no "access denied
    means elevated" rule); the reason is logged; the installer logs
    whether /quit stopped the server
m3  the elevation hand-off never hands off twice
m1  on a changed pipe owner or DACL the server restores them and serves on
m7  the client bounds counts and string lengths while it deserializes
m6  the installer does not log a hand-off as a deploy result

Nothing in the fork compiles locally (CI builds it), so these pin source
shapes. KAOKE_WEASEL_DIR may point at another checkout of the fork.
"""
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WEASEL = Path(os.environ.get("KAOKE_WEASEL_DIR") or ROOT / "weasel")
NSI = ROOT / "installer" / "kaoke.nsi"
SERVER = "WeaselIPCServer/WeaselServerImpl.cpp"


@pytest.fixture(scope="module")
def src():
    if not (WEASEL / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")

    def read(rel):
        path = WEASEL / rel
        if not path.is_file():
            return ""
        return path.read_text(encoding="utf-8-sig")

    return read


@pytest.fixture(scope="module")
def nsi():
    """kaoke.nsi without comment lines."""
    return "\n".join(ln for ln in NSI.read_text(encoding="utf-8").splitlines()
                     if not ln.strip().startswith((";", "#")))


def body(text, signature, indent=""):
    """The text from `signature` to the function's closing brace: the first
    line that is only `indent` + "}"."""
    assert signature in text, signature
    i = text.index(signature)
    m = re.compile(r"^" + indent + r"}\r?$", re.M).search(text, i)
    assert m, signature
    return text[i:m.end()]


def code(text):
    """`text` without // and /* */ comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def nsis_function(text, name):
    m = re.search(r"^Function " + re.escape(name) + r"\b.*?^FunctionEnd", text, re.M | re.S)
    assert m, name
    return m.group(0)


# ---------------------------------------------------------------- m2


def test_m2_unreadable_client_token_stays_refused_and_is_logged(src):
    fn = code(body(src(SERVER), "bool PipeServer::_ClientMayControl("))
    # No "access denied means elevated or SYSTEM" rule: a sandboxed client
    # controls the security of the token the pipe captures.
    assert "ERROR_ACCESS_DENIED" not in fn
    imp = fn.index("ImpersonateNamedPipeClient(pipe)")
    opened = fn.index("OpenThreadToken(::GetCurrentThread(), TOKEN_QUERY, TRUE")
    revert = fn.index("RevertToSelf()")
    assert imp < opened < revert
    # Nothing returns while the thread impersonates the client.
    assert "return" not in fn[opened:revert]
    assert "TerminateProcess" in fn[revert:]
    # The error is taken before RevertToSelf can change it, then logged.
    assert fn.index("GetLastError()", opened) < revert
    refused = fn[revert:]
    assert re.search(r"if \(!opened \|\| token == NULL\) \{\s*_Log\(.*?open_error\);\s*"
                     r"return false;", refused, re.S)
    assert "TokenSandboxState(token) == 0" in fn


def test_m2_installer_logs_whether_quit_stopped_the_server(nsi):
    for name in ("StopServer", "un.StopServer"):
        assert f"Call {name}" in nsi
    fn = nsis_function(nsi.replace("${un}", ""), "StopServer")
    quit_ = fn.index("KaokeServer.exe\" /quit'")
    wait = fn.index('FindWindow $2 "KaokeTypingIPCWindow_1.0"')
    kill = fn.index("taskkill.exe\" /F /IM KaokeServer.exe'")
    log = fn.index('DetailPrint "taskkill /IM KaokeServer.exe exit code: $0')
    assert quit_ < wait < kill < log
    # Bounded wait (10 x 300 ms), and the caller's registers are kept.
    assert "${OrIf} $1 >= 10" in fn and "Sleep 300" in fn
    assert re.search(r"Push \$1\s+Push \$2", fn) and re.search(r"Pop \$2\s+Pop \$1\s+FunctionEnd", fn)


def test_m2_window_class_matches_the_server(src):
    assert '#define WEASEL_IPC_WINDOW L"KaokeTypingIPCWindow_1.0"' in src("include/WeaselIPC.h")


# ---------------------------------------------------------------- m3


def test_m3_hand_off_passes_a_marker_and_never_hands_off_twice(src):
    elev = code(src("include/KaokeElevation.h"))
    assert 'constexpr wchar_t kHandOffMarker[] = L"/kaoke-handed-off";' in elev
    run = body(elev, "inline Where RunUnelevated(const std::wstring& params, bool handed_off)")
    # A handed-off process that is still elevated refuses, with a log line,
    # before it looks at the shell or starts anything.
    guard = run.index("if (handed_off) {")
    assert run.index("if (level != Level::kElevated)") < guard
    refuse = run[guard:run.index("}", guard)]
    assert "OutputDebugStringW(" in refuse and "return Where::kRefused;" in refuse
    assert guard < run.index("DesktopShell(") < run.index("ShellExecuteThroughShell(")
    # The start through the shell carries the marker as its last argument.
    assert re.search(r"params\.empty\(\) \? std::wstring\(kHandOffMarker\)\s*"
                     r": params \+ L\" \" \+ kHandOffMarker;", run)
    assert "ShellExecuteThroughShell(exe, marked)" in run
    # The explorer.exe fallback cannot carry it: not when Explorer started us.
    assert run.index("if (StartedByExplorer()) {") < run.index("ShellExecuteW(")


def test_m3_marker_is_cut_off_before_the_arguments_are_read(src):
    elev = code(src("include/KaokeElevation.h"))
    take = body(elev, "inline bool TakeHandOffMarker(wchar_t* cmdline)")
    assert "cmdline[cut] = L'\\0';" in take and "cmdline[cut - 1] != L' '" in take
    for rel, arg in (("WeaselServer/WeaselServer.cpp", "lpstrCmdLine"),
                     ("WeaselDeployer/WeaselDeployer.cpp", "lpCmdLine")):
        s = code(src(rel))
        main = s[s.index("{", s.index("_tWinMain(")):]
        # The first use of the arguments in main is cutting the marker off.
        first = re.search(r"\b" + arg + r"\b", main)
        assert main[:first.end() + 1].rstrip().endswith(
            f"const bool handed_off = kaoke::TakeHandOffMarker({arg})"), rel
        assert f"kaoke::RunUnelevated({arg}, handed_off)" in main, rel


def test_m3_started_by_explorer_fails_safe(src):
    elev = code(src("include/KaokeElevation.h"))
    fn = body(elev, "inline bool StartedByExplorer()")
    assert "#include <tlhelp32.h>" in elev
    assert re.search(r"if \(snap == INVALID_HANDLE_VALUE\)\s*return true;", fn)
    assert "bool explorer = !found;" in fn
    assert '_wcsicmp(entry.szExeFile, L"explorer.exe") == 0' in fn
    assert "CloseHandle(snap)" in fn


# ---------------------------------------------------------------- m4

MANUAL = ROOT / "docs" / "testing" / "manual-install-test.md"


def manual_part(letter):
    """Section 13's part `letter` (from **<letter>. to the next part)."""
    text = MANUAL.read_text(encoding="utf-8")
    sec = text[text.index("## 13."):]
    start = sec.index(f"**{letter}. ")
    nxt = re.search(r"^\*\*[A-Z]\. ", sec[start + 3:], re.M)
    return sec[start:start + 3 + nxt.start()] if nxt else sec[start:]


def test_m4_gui_exit_codes_are_read_with_start_process_wait():
    """KaokeDeployer is a GUI-subsystem exe: PowerShell's & does not wait
    for it, and $LASTEXITCODE is not its exit code."""
    text = MANUAL.read_text(encoding="utf-8")
    assert not re.search(r"Kaoke(?:Deployer|Server)\.exe'[^`\n]*;\s*\$LASTEXITCODE", text)
    e = manual_part("E")
    assert ("(Start-Process 'C:\\Program Files\\KaokeTyping\\KaokeDeployer.exe' "
            "-ArgumentList '/deploy' -Wait -PassThru).ExitCode") in e


# ---------------------------------------------------------------- m1 / concern 1


def test_m1_instances_can_restore_their_own_security(src):
    create = code(body(src("WeaselIPC/PipeChannel.cpp"), "HANDLE PipeChannelBase::_CreateServerPipe("))
    # FIELD-4: WRITE_DAC only; WRITE_OWNER made every later instance fail
    # (test_fork_field4.py).
    assert re.search(r"PIPE_ACCESS_DUPLEX \| WRITE_DAC \|\s*\(first", create)
    keep = code(body(src(SERVER), "bool PipeServer::_KeepSecurity(HANDLE pipe)"))
    assert keep.index("if (_SecurityUnchanged(pipe))") < keep.index("SetSecurityInfo(")
    # The DACL is restored; a changed owner stops the server.
    assert "SE_KERNEL_OBJECT, DACL_SECURITY_INFORMATION" in keep
    assert "OWNER_SECURITY_INFORMATION" not in keep
    assert "dacl(dacl_at_start)" in keep
    assert re.search(r"owner_now != owner_at_start\) \{[^}]*Stopping[^}]*return false;", keep, re.S)
    assert keep.index("owner_now != owner_at_start") < keep.index("SetSecurityInfo(")
    # Restored means read back equal; otherwise the server stops.
    assert re.search(r"if \(err != ERROR_SUCCESS \|\| !_SecurityUnchanged\(pipe\)\) \{"
                     r"[^}]*Stopping[^}]*return false;", keep, re.S)
    assert keep.count("_Log(") == 4  # no saved copy, owner changed, cannot restore, restored
    assert keep.rstrip().endswith("return true;\n}") or keep.rstrip().endswith("return true;\r\n}")


def test_m1_restore_only_through_an_instance_of_our_own_pipe(src):
    nxt = code(body(src(SERVER), "bool PipeServer::_NextInstance(HANDLE held)"))
    assert "const bool ours = !_Invalid(held);" in nxt
    # Restored before the creation (so a DACL without this user's
    # FILE_CREATE_PIPE_INSTANCE cannot stop the server), once more after an
    # ERROR_ACCESS_DENIED, and the new instance only while one is held.
    assert nxt.index("if (ours && !_KeepSecurity(held))") < nxt.index("_CreateServerPipe(false)")
    assert re.search(r"if \(_Invalid\(next\) && ours && ::GetLastError\(\) == ERROR_ACCESS_DENIED\) \{"
                     r"\s*if \(!_KeepSecurity\(held\)\)\s*return false;\s*next = _CreateServerPipe\(false\);", nxt)
    assert re.search(r"const bool kept = ours \? _KeepSecurity\(next\)\s*"
                     r": _PipeOwnerIsCurrentUser\(next\) &&\s*_SecurityUnchanged\(next\);", nxt)
    assert "if (!kept || !_PipeOwnerIsCurrentUser(next)) {" in nxt


def test_m1_listen_serves_on_but_not_the_connection_made_meanwhile(src):
    listen = code(body(src(SERVER), "void PipeServer::Listen("))
    assert "_NextInstance(INVALID_HANDLE_VALUE)" in listen
    unchanged = listen.index("const bool unchanged = _SecurityUnchanged(pipe);")
    nxt = listen.index("if (!_NextInstance(pipe)) {")
    drop = listen.index("if (!unchanged) {")
    thread = listen.index("boost::thread th(")
    assert unchanged < nxt < drop < thread
    dropped = listen[drop:thread]
    assert "_FinalizePipe(pipe);" in dropped and "continue;" in dropped
    assert "return;" not in dropped
    # The old exit on any change is gone.
    assert "owner or DACL changed. Stopping." not in listen


def test_m1_identity_doc_says_what_holds():
    doc = (ROOT / "docs" / "identity.md").read_text(encoding="utf-8")
    flat = " ".join(doc.split())
    assert "This works for every client, including elevated ones" not in flat
    assert "Since Pass B it can no longer *make* that moment" not in flat
    assert "notices the changed DACL at its next accepted connection and exits" not in flat
    for needle in ("Whether a Medium server can read the captured token of an **elevated** client is not proven",
                   "`ERROR_ACCESS_DENIED` is deliberately not read as \"elevated or SYSTEM\"",
                   # FIELD-4: the DACL only (no instance has WRITE_OWNER).
                   "it sets the recorded one again with `SetSecurityInfo`",
                   "It exits only if restoring fails, or if the owner changed",
                   "no longer *end* a running server",
                   "It can still use the moments it does not make"):
        assert needle in flat, needle


# ---------------------------------------------------------------- m7


def test_m7_replies_are_read_with_a_bounded_archive(src):
    des = code(src("WeaselIPC/Deserializer.h"))
    arch = des[des.index("class BoundedWiarchive"):des.index("template <typename T>")]
    assert "public boost::archive::text_wiarchive_impl<BoundedWiarchive>" in arch
    for ipp in ("basic_text_iarchive.ipp", "text_wiarchive_impl.ipp"):
        assert f"#include <boost/archive/impl/{ipp}>" in des, ipp
    assert "init();" in arch  # the header is read and checked as before
    # Lists: the count is checked before boost reserves/resizes the vector.
    count = body(arch, "  void load(boost::serialization::collection_size_type& t)", indent="  ")
    assert count.index("load(n);") < count.index("if (n > max_items_)") < count.index("throw_exception(")
    # Strings: the length is checked before the string is resized.
    wstr = body(arch, "  void load(std::wstring& ws)", indent="  ")
    assert wstr.index("*this >> size;") < wstr.index("if (size > max_chars_)") < wstr.index("ws.resize(size);")
    assert wstr.index("throw_exception(") < wstr.index("ws.resize(size);")


def test_m7_try_deserialize_caps_the_reply_and_uses_the_bounded_archive(src):
    des = code(src("WeaselIPC/Deserializer.h"))
    assert "constexpr size_t kMaxReplyChars = 32 * 1024;" in des
    assert "constexpr size_t kMaxReplyItems = 100;" in des
    fn = des[des.index("bool TryDeserialize("):des.index("class Deserializer {")]
    assert "size_t max_items = kMaxReplyItems" in fn
    assert fn.index("if (text.size() > kMaxReplyChars) {") < fn.index("try {")
    assert "BoundedWiarchive ia(ss, max_items, text.size());" in fn
    assert "text_wiarchive ia(" not in fn
    assert "MessageBox" not in fn
    # No other plain text_wiarchive reads a server reply in the client.
    for rel in ("WeaselIPC/ContextUpdater.cpp", "WeaselIPC/Styler.cpp", "WeaselIPC/Configurator.cpp",
                "WeaselIPC/ActionLoader.cpp", "WeaselIPC/Committer.cpp", "WeaselIPC/ResponseParser.cpp"):
        assert "text_wiarchive" not in code(src(rel)), rel
    cand = code(body(src("WeaselIPC/ContextUpdater.cpp"), "void ContextUpdater::_StoreCand("))
    assert "TryDeserialize(value, loaded, kMaxCandidates)" in cand
    assert "static constexpr size_t kMaxCandidates = 100;" in code(src("WeaselIPC/ContextUpdater.cpp"))


# ---------------------------------------------------------------- m6


def test_m6_deployer_hand_off_has_its_own_exit_code(src):
    dep = code(src("WeaselDeployer/WeaselDeployer.cpp"))
    assert "static constexpr int kExitHandedOff = 2;" in dep
    sw = dep[dep.index("switch (kaoke::RunUnelevated(lpCmdLine, handed_off)) {"):]
    handed = sw[sw.index("case kaoke::Where::kHandedOff:"):sw.index("default:")]
    assert "return kExitHandedOff;" in handed and "return 0;" not in handed
    # Run() and everything it returns are 0 or 1 (the /kaoke-* settings
    # actions also 3 or 4, never 2: see the test below), so 2 is unambiguous.
    run = body(dep, "static int Run(LPTSTR lpCmdLine) {")
    returns = {m.group(1) for m in re.finditer(r"return ([^;]+);", run)}
    assert returns == {"0", "RunKaokeCli(configurator)",
                       "configurator.UpdateWorkspace()",
                       "configurator.DictManagement()",
                       "configurator.SyncUserData()",
                       "configurator.Run(installing)"}, returns
    conf = code(src("WeaselDeployer/Configurator.cpp"))
    for name in ("int Configurator::Run(", "int Configurator::UpdateWorkspace(",
                 "int Configurator::DictManagement(", "int Configurator::SyncUserData("):
        fn = body(conf, name)
        for m in re.finditer(r"return ([^;]+);", fn):
            assert m.group(1) in ("0", "1", "UpdateWorkspace(reconfigured)"), (name, m.group(0))


def test_m6_settings_actions_never_return_the_hand_off_code(src):
    """Plan 4 Task 5: KaokeDeployer.exe /kaoke-* returns 0, 1, 3 or 4."""
    actions_h = code(src("WeaselDeployer/kaoke/KaokeActions.h"))
    values = dict(re.findall(r"constexpr int (kExit\w+) = (\d+);", actions_h))
    assert values == {"kExitDone": "0", "kExitFailed": "1",
                      "kExitRefused": "3", "kExitBadInput": "4"}
    actions = code(src("WeaselDeployer/kaoke/KaokeActions.cpp"))
    # Every return expression, exactly. The int-returning ones are exit
    # constants, `code`/`rc` (set only to kExitRefused/kExitFailed), the
    # action helpers, or ExitCodeOf (0 or 1); the rest are optionals.
    returns = {" ".join(m.group(1).split())
               for m in re.finditer(r"return ([^;]+);", actions)}
    assert returns == {
        "kExitBadInput", "kExitFailed", "kExitRefused", "code", "rc",
        "outcome == SaveOutcome::kSaved ? kExitDone : kExitFailed",
        "WriteFileAtomicUnique(out, text) ? kExitDone : kExitFailed",
        "ExitCodeOf(SaveAndDeploy(changes, deploy))",
        "Suggest(args[1], args[2], paths)",
        "SelectKeyAction(args[1], paths, deploy)",
        "AddPhrase(args[1], args[2], paths, deploy)",
        "std::nullopt", "SelectKey::kSpace", "SelectKey::kEnter",
        "SelectKey::kBoth",
        "std::optional<std::string>(std::move(bytes))",
        "std::optional<std::string>(std::string())",
    }, returns
    for target in re.findall(r"\*code = (\w+);", actions):
        assert target in ("kExitRefused", "kExitFailed"), target
    assert re.findall(r"int (?:code|rc) = (\w+);", actions) == ["kExitFailed", "kExitFailed"]
    cli = code(src("WeaselDeployer/KaokeCli.cpp"))
    run = body(cli, "int RunKaokeCli(Configurator& configurator) {")
    for m in re.finditer(r"return ([^;]+);", run):
        assert m.group(1) in ("kExitFailed", "configurator.DeployAndVerify()",
                              "RunSettingsAction(args, paths, deploy)"), m.group(0)


def test_m6_installer_does_not_log_a_hand_off_as_deployed(nsi):
    m = re.search(r"\$\{If\} \$Account = 0\s+ClearErrors\s+"
                  r"ExecWait '\"\$INSTDIR\\KaokeDeployer.exe\" /deploy' \$0\s+"
                  r"\$\{If\} \$\{Errors\}\s+DetailPrint \"[^\"]*could not be started[^\"]*\"\s+"
                  r"\$\{ElseIf\} \$0 = 2\s+DetailPrint \"([^\"]*)\"\s+"
                  r"\$\{ElseIf\} \$0 = 0\s+DetailPrint \"([^\"]*)\"\s+"
                  r"\$\{Else\}\s+DetailPrint \"([^\"]*\$0[^\"]*)\"\s+\$\{EndIf\}", nsi)
    assert m, "deploy result is not logged per exit code"
    handed, done, other = m.groups()
    assert "asynchronous" in handed and "not known" in handed
    assert "0" not in handed  # no exit code that reads as "deployed"
    assert "deployed" in done
    assert "not deployed" in other
    # The old one-size line is gone.
    assert 'DetailPrint "KaokeDeployer.exe /deploy exit code: $0"' not in nsi


# ---------------------------------------------------------------- m5


def test_m5_manual_test_covers_mouse_candidate_selection_in_word():
    a = manual_part("A")
    step = a[a.index("6. "):]
    for needle in ("Word", "คลิกเมาส์", "ล้อเมาส์", "คำที่คลิก"):
        assert needle in step, needle
    assert "| 13A6 Word:" in MANUAL.read_text(encoding="utf-8")
