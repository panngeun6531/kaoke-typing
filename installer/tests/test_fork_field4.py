"""Static checks of the weasel fork and the installer for FIELD-4
(.superpowers/sdd/2026-12-14-plan2-weasel-fork-and-installer/progress.md,
FIELD TEST 4, and field4-report.md): after sign-in no KaokeServer survived,
because every server start shut the running server down ("restart if
already running") and every app's IME started one whenever it could not
connect.

1  a plain start exits if a server runs; only /restart replaces it; the
   single-instance mutex comes before any heavy work
2  the IME starts a server at most once per 10 s per process, never while
   the server's mutex exists, never from a sandboxed app (T7)
3  the server writes why it does not serve or stops to KaokeServer.log
4  while the server initializes, clients wait (pipe busy) or pass keys
   through and retry later; they never start another server
5  (found by the CI test) no pipe instance asks for WRITE_OWNER: that made
   CreateNamedPipe fail for every instance after the first, so each server
   stopped at its first client

Nothing in the fork compiles locally (CI builds it, and install-smoke runs
the concurrency test of tools/ci_install_smoke.ps1), so these pin source
shapes. KAOKE_WEASEL_DIR may point at another checkout of the fork.
"""
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WEASEL = Path(os.environ.get("KAOKE_WEASEL_DIR") or ROOT / "weasel")
NSI = ROOT / "installer" / "kaoke.nsi"
MAIN = "WeaselServer/WeaselServer.cpp"
APP = "WeaselServer/WeaselServerApp.cpp"
IMPL = "WeaselIPCServer/WeaselServerImpl.cpp"
TSF = "WeaselTSF/WeaselTSF.cpp"
LOG = "include/KaokeServerLog.h"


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


# ---------------------------------------------------------------- 1 server


def test_1_no_implicit_restart_in_winmain(src):
    main = code(body(src(MAIN), "int WINAPI _tWinMain("))
    # Upstream's "restart if already running" block is gone: the only
    # shutdown request in WinMain is /quit's.
    assert main.count("ShutdownServer()") == 1
    quit_block = main[main.index("if (quit) {"):]
    assert quit_block.index("ShutdownServer()") < quit_block.index("return 0;")
    assert "int retry" not in main


def test_1_mutex_before_any_heavy_work_and_after_t7_l1(src):
    main = code(body(src(MAIN), "int WINAPI _tWinMain("))
    take = main.index("TakeServerInstance(restart)")
    assert main.index("level == kaoke::Level::kSandboxed") < take
    assert main.index("kaoke::RunUnelevated(lpstrCmdLine, handed_off)") < take
    # (/userdir creates the user folder earlier and returns; rindex is the
    # server's own.)
    for later in ("WeaselServerApp app;", "check_update()", "CreateDirectory(WeaselUserDataPath()"):
        assert take < main.rindex(later), later
    assert re.search(r'const bool restart = !wcscmp\(L"/restart", lpstrCmdLine\);\s*'
                     r"if \(TakeServerInstance\(restart\) == NULL\)\s*return 0;", main)
    # The server no longer creates the mutex late (after RIME setup).
    start = code(body(src(IMPL), "int ServerImpl::Start()"))
    assert "CreateMutex" not in start
    assert "CreateFirstInstance()" in start


def test_1_plain_start_exits_and_only_restart_asks_to_quit(src):
    take = code(body(src(MAIN), "static HANDLE TakeServerInstance(bool restart)"))
    assert "CreateMutexW(NULL, FALSE, name.c_str())" in take
    assert "weasel::ServerInstanceMutexName()" in take
    # Ours only if it did not exist; another server's handle is closed.
    assert "mutex != NULL && err != ERROR_ALREADY_EXISTS" in take
    assert "::CloseHandle(mutex);" in take
    plain = take.index("if (!restart) {")
    assert take.index("return NULL;", plain) < take.index("ShutdownServer()")
    # /restart: asks on a thread, stops asking once it owns the mutex, and
    # gives up after the deadline.
    assert "std::thread(" in take and ".detach()" in take
    assert "client.Connect() && !stop->load()" in take
    assert take.index("stop->store(true);") < take.index("return mutex;")
    assert "kRestartWaitMs" in take and "GetTickCount64() >= deadline" in take
    assert "kRestartWaitMs = 15000" in src(MAIN)


def test_1_shared_mutex_name_and_existence_check(src):
    ipc = src("include/WeaselIPC.h")
    name = body(ipc, "inline std::wstring ServerInstanceMutexName()")
    # The name earlier builds used ("(KAOKETYPING)Furandōru-Sukāretto-" +
    # user), escaped so it does not depend on the source encoding.
    assert r'L"(KAOKETYPING)Furandōru-Sukāretto-"' in name
    assert "getUsername()" in name
    exists = code(body(ipc, "inline bool ServerInstanceExists()"))
    assert "OpenMutexW(SYNCHRONIZE, FALSE" in exists
    assert "CloseHandle(mutex)" in exists
    assert "ERROR_ACCESS_DENIED" in exists


def test_1_restart_callers(src):
    # KaokeSetup's restart: /restart as the desktop user, plain explorer
    # start (I2) as another account, nothing without a desktop user.
    setup = code(src("WeaselSetup/WeaselSetup.cpp"))
    assert re.search(r'if \(account == kaoke::Account::kDesktopUser\)\s*'
                     r'ShellExecuteW\(NULL, L"open", \(dir \+ L"\\\\KaokeServer.exe"\).c_str\(\),\s*'
                     r'L"/restart"', setup)
    assert re.search(r"else if \(account != kaoke::Account::kNoDesktopUser\)\s*"
                     r'start_as_desktop_user\(dir \+ L"\\\\KaokeServer.exe"\);', setup)
    # The language bar's "Rerun service" restarts.
    langbar = code(src("WeaselTSF/LanguageBar.cpp"))
    rerun = langbar[langbar.index("if (wID == ID_WEASELTRAY_RERUN_SERVICE)"):]
    assert rerun.index("RestartServerAsync(dir);") < rerun.index("} else")
    restart = code(body(src(TSF), "static DWORD WINAPI StartServiceThread("))
    assert 'L"\\\\KaokeServer.exe").c_str(), L"/restart"' in restart
    # start_service.bat stays a plain start (no /restart).
    bat = src("output/start_service.bat")
    assert 'start "" "%~dp0KaokeServer.exe"' in bat and "/restart" not in bat


def test_1_installer_and_run_value_stay_plain_starts(nsi):
    # The Run value (sign-in) and the installer's explorer.exe hand-off are
    # plain starts: neither may replace a running server, and explorer.exe
    # cannot pass arguments. The installer stops every server first.
    assert re.search(r'WriteRegStr HKLM "\$\{REG_RUN_KEY\}" "\$\{RUN_VALUE\}" '
                     r"'\"\$INSTDIR\\KaokeServer.exe\"'", nsi)
    assert "/restart" not in nsi
    main = nsi[nsi.index('Section "Kaoke Typing"'):]
    assert main.index("Call StopServer") < main.index(
        "Exec '\"$WINDIR\\explorer.exe\" \"$INSTDIR\\KaokeServer.exe\"'")


# ---------------------------------------------------------------- 2 IME


def test_2_ime_launch_is_gated_and_backed_off(src):
    tsf = src(TSF)
    launch = code(body(tsf, "void LaunchStartServiceAsync("))
    sandbox = launch.index("CurrentProcessSandboxState() != 0")
    exists = launch.index("weasel::ServerInstanceExists()")
    backoff = launch.index("now - last < kAutoLaunchIntervalMs")
    claim = launch.index("g_last_auto_launch.compare_exchange_strong(last, now)")
    go = launch.index("LaunchServerAsyncImpl(dir, false);")
    assert sandbox < exists < backoff < claim < go
    # Nothing is launched (only `return`) while the mutex exists.
    assert re.search(r"if \(weasel::ServerInstanceExists\(\)\)\s*return;", launch)
    assert "kAutoLaunchIntervalMs = 10000" in tsf
    assert "std::atomic<ULONGLONG> g_last_auto_launch{0};" in tsf
    # noexcept: the mutex check cannot throw out of it.
    assert re.search(r"try \{\s*if \(weasel::ServerInstanceExists\(\)\)\s*return;\s*\} "
                     r"catch \(\.\.\.\) \{\s*return;\s*\}", launch)


def test_2_restart_has_no_back_off_but_keeps_t7(src):
    restart = code(body(src(TSF), "void RestartServerAsync("))
    assert "CurrentProcessSandboxState() != 0" in restart
    assert "ServerInstanceExists" not in restart and "g_last_auto_launch" not in restart
    assert "LaunchServerAsyncImpl(dir, true);" in restart


# ---------------------------------------------------------------- 3 log


def test_3_server_log_file(src):
    log = src(LOG)
    assert 'L"KaokeServer.log"' in log and "WeaselLogPath()" in log
    write = code(body(log, "inline void ServerLog("))
    assert "OutputDebugStringW" in write
    assert write.index("OutputDebugStringW") < write.index("ServerLogToFile()")
    assert "FILE_APPEND_DATA" in write and "OPEN_ALWAYS" in write
    assert "kServerLogMaxBytes" in write and "MOVEFILE_REPLACE_EXISTING" in write
    allowed = code(body(log, "inline bool ServerLogToFile()"))
    # L1 / service accounts / T7: no file write from those processes.
    for needle in ("TokenElevationTypeFull", "SECURITY_MANDATORY_SYSTEM_RID",
                   "TokenSandboxState(token) == 0"):
        assert needle in allowed, needle
    # RIME's CleanOldLogs removes only rime.weasel.* files.
    assert not re.search(r'L"rime\.weasel', log)


def test_3_every_exit_reason_is_logged(src):
    main = src(MAIN)
    for needle in ("plain start exits", "/restart: asking the running KaokeServer to quit",
                   "did not exit within", "cannot create the single-instance mutex",
                   "(T7); not serving", "(L1). This process exits", "(L1); not serving",
                   "service account; not serving", "/quit: asking", "an exception ended the server",
                   'L"exiting (code "', 'L"starting"'):
        assert needle in main, needle
    m = code(body(main, "int WINAPI _tWinMain("))
    assert "OutputDebugStringW(" not in m  # everything goes through ServerLog*
    app = src(APP)
    for needle in ("cannot serve: the IPC pipe could not be created",
                   "RIME initialized; serving.", "stopped serving (code ",
                   "Quit chosen in the tray or language-bar menu."):
        assert needle in app, needle
    impl = src(IMPL)
    shutdown = code(body(impl, "DWORD ServerImpl::OnShutdownServer("))
    assert shutdown.index("ServerLogInfo(") < shutdown.index("Stop();")
    assert "DescribeClientProcess(m_conn ? m_conn->client_pid : 0)" in shutdown
    assert "GetNamedPipeClientProcessId(pipe, &pid)" in impl
    assert "kaoke::ServerLogWarning(msg);" in body(impl, "void PipeServer::_Log(")
    for needle in ('WM_CLOSE received; stopping.', "the Windows session is ending.",
                   "the IPC pipe can no longer be served"):
        assert needle in impl, needle


# ---------------------------------------------------------------- 4 init


def test_4_pipe_exists_before_rime_initializes(src):
    run = code(body(src(APP), "int WeaselServerApp::Run()"))
    # Clients that connect while RIME initializes reach the pipe (their
    # request waits for the listener) or find it busy and wait within their
    # budget; they do not fail and launch.
    assert run.index("m_server.Start()") < run.index("m_handler->Initialize();") \
        < run.index("m_server.Run();")


def test_4_clients_wait_within_their_budget_and_keys_pass_through(src):
    header = src("include/PipeChannel.h")
    assert "kWaitBudgetMs = 5000" in header
    connect = code(body(src("WeaselIPC/PipeChannel.cpp"), "HANDLE PipeChannelBase::_Connect("))
    assert "WaitNamedPipe(" in connect and "now >= deadline" in connect
    key = code(body(src("WeaselTSF/KeyEventSink.cpp"), "void WeaselTSF::_ProcessKeyEvent("))
    assert re.search(r"if \(!_EnsureServerConnected\(\)\) \{\s*\*pfEaten = FALSE;\s*return;", key)
    ensure = code(body(src(TSF), "bool WeaselTSF::_EnsureServerConnected()"))
    # The only start the IME makes is the gated, backed-off one.
    assert ensure.count("LaunchStartServiceAsync(") == 1
    assert "RestartServerAsync(" not in ensure and "ShellExecute" not in ensure


# ---------------------------------------------------------------- 5 instances


def test_5_no_pipe_instance_asks_for_write_owner(src):
    create = code(body(src("WeaselIPC/PipeChannel.cpp"), "HANDLE PipeChannelBase::_CreateServerPipe("))
    # CreateNamedPipe of a later instance fails with ERROR_ACCESS_DENIED when
    # it asks for WRITE_OWNER, whatever the DACL grants.
    assert "WRITE_OWNER" not in create
    assert re.search(r"DWORD open_mode = PIPE_ACCESS_DUPLEX \| WRITE_DAC \|\s*"
                     r"\(first \? FILE_FLAG_FIRST_PIPE_INSTANCE : 0\);", create)
    impl = code(src(IMPL))
    assert "WRITE_OWNER" not in impl
    # Nothing tries to set the owner (that needs WRITE_OWNER).
    for m in re.finditer(r"SetSecurityInfo\((.*?)\);", impl, re.S):
        assert "OWNER_SECURITY_INFORMATION" not in m.group(1)
    # The pipe server's own reads still check the owner.
    assert "OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION" in body(
        src(IMPL), "bool PipeServer::_ReadSecurity(")
