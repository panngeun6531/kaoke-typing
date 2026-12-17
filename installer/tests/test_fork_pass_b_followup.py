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
