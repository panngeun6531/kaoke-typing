"""Static checks of the weasel fork for the Pass B security fixes.

Nothing in the fork compiles locally (CI builds it), so these tests pin the
source shapes of the end-of-plan security review findings
(.superpowers/sdd/2026-12-14-plan2-weasel-fork-and-installer/
end-security-review.md) and of risk T7:

H1  sessions bound to the pipe connection that created them
M1  per-connection request and reply buffers
M2  control commands only from Medium+ clients that are not AppContainers
M3  strict server check in Medium/High clients; server re-verifies its DACL
L1  server and deployer never work on user data elevated
L2  no machine-wide WER DumpFolder
L3  start/stop_service.bat run the server by full path
L4  client reply parser bounded
L5  no WinSparkle with the placeholder key
T7  a sandboxed server exits before taking the mutex or the pipe

Every test fails on fork 40b5362 (before Pass B). KAOKE_WEASEL_DIR may point
at another checkout of the fork to show that.
"""
import os
import re
from pathlib import Path

import pytest

WEASEL = Path(os.environ.get("KAOKE_WEASEL_DIR")
              or Path(__file__).resolve().parents[2] / "weasel")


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


SERVER = "WeaselIPCServer/WeaselServerImpl.cpp"
SESSION_COMMANDS = (
    "WEASEL_IPC_ECHO", "WEASEL_IPC_END_SESSION", "WEASEL_IPC_PROCESS_KEY_EVENT",
    "WEASEL_IPC_FOCUS_IN", "WEASEL_IPC_FOCUS_OUT", "WEASEL_IPC_UPDATE_INPUT_POS",
    "WEASEL_IPC_COMMIT_COMPOSITION", "WEASEL_IPC_CLEAR_COMPOSITION",
    "WEASEL_IPC_SELECT_CANDIDATE_ON_CURRENT_PAGE",
    "WEASEL_IPC_HIGHLIGHT_CANDIDATE_ON_CURRENT_PAGE", "WEASEL_IPC_CHANGE_PAGE",
)


def allowed_cases(src):
    """{command: the statement its case group returns} from _Allowed."""
    fn = code(body(src(SERVER), "bool ServerImpl::_Allowed("))
    cases, group, in_body = {}, [], False
    for line in fn.splitlines():
        m = re.match(r"\s*(?:case (WEASEL_IPC_\w+)|(default)):", line)
        if m:
            if in_body:  # a new group of labels starts
                group, in_body = [], False
            group.append(m.group(1) or m.group(2))
            continue
        if group and line.strip() and line.strip() != "}":
            in_body = True
            for name in group:
                cases.setdefault(name, []).append(line.strip())
    return {k: " ".join(v) for k, v in cases.items()}


# ---------------------------------------------------------------- H1


def test_h1_every_session_request_must_name_an_own_session(src):
    cases = allowed_cases(src)
    for name in SESSION_COMMANDS:
        assert cases.get(name) == "return _Owns(conn, msg.lParam);", name
    owns = code(body(src(SERVER), "bool ServerImpl::_Owns("))
    assert "it->second == conn.id" in owns and "ipc_id == 0" in owns


def test_h1_refused_before_anything_is_looked_up(src):
    fn = code(body(src(SERVER), "DWORD ServerImpl::HandlePipeMessage("))
    assert fn.index("_Allowed(conn, pipe_msg)") < fn.index("MAP_PIPE_MSG_HANDLE")
    assert re.search(r"if \(!_Allowed\(conn, pipe_msg\)\)\s*return 0;", fn)


def test_h1_start_session_records_owner_and_disconnect_ends_sessions(src):
    s = src(SERVER)
    start = code(body(s, "DWORD ServerImpl::OnStartSession("))
    assert "m_session_owner[ipc_id] = m_conn->id;" in start
    assert "kMaxSessionsPerConnection" in start
    drop = code(body(s, "void ServerImpl::_DropConnection("))
    assert "RemoveSession(ipc_id)" in drop
    run = code(body(s, "int ServerImpl::Run()"))
    assert "_DropConnection(conn);" in run
    assert "m_session_owner.erase(lParam);" in code(body(s, "DWORD ServerImpl::OnEndSession("))


def test_h1_lookups_never_create_entries_and_ids_are_random(src):
    h = code(src("include/RimeWithWeasel.h"))
    cpp = code(src("RimeWithWeasel/RimeWithWeasel.cpp"))
    assert "m_session_status_map[" not in h + cpp
    assert "m_session_status_map.find(ipc_id)" in h
    assert "_GenerateNewWeaselSessionId" not in cpp and "m_pid" not in h + cpp
    new_id = body(cpp, "WeaselSessionId RimeWithWeaselHandler::_NewSessionId()")
    assert "BCryptGenRandom" in new_id and "id != 0" in new_id
    key = body(cpp, "BOOL RimeWithWeaselHandler::ProcessKeyEvent(")
    assert key.index("!has_session(ipc_id)") < key.index("process_key(")


# ---------------------------------------------------------------- M1


def test_m1_each_connection_has_its_own_buffers(src):
    s = code(src(SERVER))
    thread = body(s, "void PipeServer::_ProcessPipeThread(")
    assert thread.count("std::make_unique<char[]>(buff_size)") == 2
    assert "_ReceiveMessage(pipe, &msg, sizeof(msg), request.get(), buff_size)" in thread
    assert "_WritePipe(pipe, size, reply.get())" in thread
    # No shared channel buffer on the server side.
    assert "*channel <<" not in s and "ReceiveBuffer()" not in s
    assert "_SendResponse" not in code(src("include/PipeChannel.h"))
    # Only the handler runs under the lock: no pipe I/O inside it.
    run = body(s, "int ServerImpl::Run()")
    listener = run[run.index("m_listener ="):run.index("m_on_disconnect =")]
    assert "g_api_mutex" in listener and "HandlePipeMessage(conn, msg)" in listener
    assert "_WritePipe" not in listener and "_Receive" not in listener


def test_m1_receive_touches_no_member(src):
    fn = code(body(src("WeaselIPC/PipeChannel.cpp"), "size_t PipeChannelBase::_ReceiveMessage("))
    assert "buffer" not in fn.replace("body", "") and "has_body" not in fn
    assert "memset(body, 0, body_cap)" in fn


# ---------------------------------------------------------------- M2


def test_m2_client_identity_from_the_pipe_token(src):
    fn = code(body(src(SERVER), "bool PipeServer::_ClientMayControl("))
    order = [fn.index(x) for x in ("ImpersonateNamedPipeClient(pipe)",
                                   "OpenThreadToken(::GetCurrentThread(), TOKEN_QUERY, TRUE",
                                   "RevertToSelf()")]
    assert order == sorted(order)
    assert "TerminateProcess" in fn
    assert "TokenSandboxState(token) == 0" in fn
    assert "GetNamedPipeClientProcessId" not in fn


def test_m2_control_commands_need_may_control(src):
    cases = allowed_cases(src)
    for name in ("WEASEL_IPC_SHUTDOWN_SERVER", "WEASEL_IPC_START_MAINTENANCE",
                 "WEASEL_IPC_END_MAINTENANCE"):
        assert cases[name] == "return conn.may_control;", name
    tray = cases["WEASEL_IPC_TRAY_COMMAND"]
    assert "_IsAsciiCommand(msg.wParam)" in tray and "_Owns(conn, msg.lParam)" in tray
    assert tray.endswith("return conn.may_control;")
    thread = code(body(src(SERVER), "void PipeServer::_ProcessPipeThread("))
    assert thread.index("_ReceiveMessage(") < thread.index("_ClientMayControl(pipe)")


# ---------------------------------------------------------------- M3


def test_m3_only_sandboxed_clients_accept_an_uninspectable_server(src):
    fn = code(body(src("WeaselIPC/PipeChannel.cpp"), "bool PipeChannelBase::_ServerIsCurrentUser("))
    assert "const bool no_info_ok = CurrentProcessSandboxState() == 1;" in fn
    assert "bool same = true;" not in fn
    assert re.search(r"if \(process == NULL\)\s*return no_info_ok;", fn)
    assert re.search(r"if \(!::GetNamedPipeServerProcessId\(pipe, &pid\)\)\s*return no_info_ok;", fn)


def test_m3_server_rechecks_owner_and_dacl_at_every_accept(src):
    s = code(src(SERVER))
    listen = body(s, "void PipeServer::Listen(")
    # Since the Pass B follow-up a change is restored, not fatal
    # (test_fork_pass_b_followup.py); the checks themselves stay.
    assert listen.index("_SecurityUnchanged(pipe)") < listen.index("_NextInstance(pipe)) {")
    assert "_SecurityUnchanged(next)" in body(s, "bool PipeServer::_NextInstance(HANDLE held)")
    assert body(s, "bool PipeServer::CreateFirstInstance()").count("_RememberSecurity(listening)") == 2
    unchanged = body(s, "bool PipeServer::_SecurityUnchanged(")
    assert "owner == owner_at_start" in unchanged and "dacl == dacl_at_start" in unchanged


# ---------------------------------------------------------------- L1


def test_l1_elevated_server_and_deployer_hand_off_to_the_shell(src):
    elev = code(src("include/KaokeElevation.h"))
    assert "TokenElevationTypeFull" in elev
    run = body(elev, "inline Where RunUnelevated(")
    assert "ShellExecuteThroughShell(exe, marked)" in run
    assert "same_user" in run
    server = code(src("WeaselServer/WeaselServer.cpp"))
    i = server.index("kaoke::RunUnelevated(lpstrCmdLine, handed_off)")
    assert i < server.index('wcscmp(L"/userdir"')
    # FIELD-4: before the single-instance mutex and /restart.
    assert i < server.index("TakeServerInstance(restart)")
    assert i < server.index("WeaselServerApp app;")
    deployer = code(src("WeaselDeployer/WeaselDeployer.cpp"))
    assert deployer.index("kaoke::RunUnelevated(lpCmdLine, handed_off)") < deployer.index(
        "CreateDirectory(WeaselUserDataPath()")


def test_l1_rime_user_dir_is_always_nul_terminated(src):
    for rel in ("RimeWithWeasel/WeaselUtility.cpp", "WeaselSetup/WeaselSetup.cpp"):
        s = code(src(rel))
        assert re.search(r'RegGetValueW\([^;]*L"RimeUserDir",\s*RRF_RT_REG_SZ', s), rel
        assert not re.search(r'RegQueryValueEx\([^;]*L"RimeUserDir"', s), rel


# ---------------------------------------------------------------- L2


def test_l2_no_machine_wide_dump_folder(src):
    s = code(src("WeaselSetup/imesetup.cpp"))
    assert not re.search(r'SetRegKeyValue\([^;]*L"DumpFolder"', s)
    assert 'RegDeleteValueW(wer, L"DumpFolder")' in s


# ---------------------------------------------------------------- L3


def test_l3_service_scripts_use_the_full_path(src):
    start = src("output/start_service.bat").splitlines()
    stop = src("output/stop_service.bat").splitlines()
    assert start == ['cd "%~dp0"', 'start "" "%~dp0KaokeServer.exe"']
    assert stop == ['cd "%~dp0"', '"%~dp0KaokeServer.exe" /q']


# ---------------------------------------------------------------- L4


def test_l4_reply_parser_is_bounded(src):
    ctx = code(src("WeaselIPC/ContextUpdater.cpp"))
    cursor = body(ctx, "void ContextUpdater::_StoreText(")
    assert "vec.size() < 3" in cursor
    cand = body(ctx, "void ContextUpdater::_StoreCand(")
    for needle in ("kMaxCandidates", "loaded.comments.resize(loaded.candies.size())",
                   "loaded.labels.resize(loaded.candies.size())",
                   "loaded.highlighted = 0;"):
        assert needle in cand, needle
    assert "MessageBox" not in code(src("WeaselIPC/Deserializer.h"))
    h = code(src("include/PipeChannel.h"))
    handle = body(h, "  bool HandleResponseData(", indent="  ")
    assert "received" in handle and "buff_size * sizeof(char)" not in handle


# ---------------------------------------------------------------- L5


def test_l5_no_winsparkle_with_the_placeholder_key(src):
    app_h = code(src("WeaselServer/WeaselServerApp.h"))
    enabled = body(app_h, "  static bool updates_enabled()", indent="  ")
    assert '"KAOKE_EDDSA_PUBLIC_KEY_PLACEHOLDER"' in enabled and "!key.empty()" in enabled
    check = body(app_h, "  static bool check_update()", indent="  ")
    assert check.index("updates_enabled()") < check.index("win_sparkle_check_update_with_ui")
    run = code(src("WeaselServer/WeaselServerApp.cpp"))
    assert run.index("if (updates) {") < run.index("win_sparkle_init();")
    assert re.search(r"if \(updates\)\s*win_sparkle_cleanup\(\);", run)


# ---------------------------------------------------------------- T7


def test_t7_sandboxed_server_exits_before_mutex_and_pipe(src):
    server = code(src("WeaselServer/WeaselServer.cpp"))
    gate = server.index("level == kaoke::Level::kSandboxed")
    # FIELD-4: the mutex (and /restart's quit request) come after the gate.
    assert gate < server.index("TakeServerInstance(restart)")
    assert gate < server.index("WeaselServerApp app;")
    # /q is handled (client only) before the gate and never falls through.
    quit_block = server[server.index("if (quit) {"):gate]
    assert "return 0;" in quit_block
    tsf = code(src("WeaselTSF/WeaselTSF.cpp"))
    # FIELD-4: the automatic start and the language bar's restart each check
    # first, then hand over to the one launcher.
    for fn in ("void LaunchStartServiceAsync(", "void RestartServerAsync("):
        launch = body(tsf, fn)
        assert launch.index("CurrentProcessSandboxState() != 0") < launch.index(
            "LaunchServerAsyncImpl(dir, "), fn
