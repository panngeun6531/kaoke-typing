"""Static checks of the weasel fork for the FIELD-2 and FIELD-3 fixes.

Nothing in the fork compiles locally (CI builds it), so these tests pin the
source shapes that the field defects came from:

FIELD-2: SearchHost.exe (strict handle checking) died when the IPC client
retried WriteFile on a pipe handle it had just closed, and the exception
escaped a TSF key-event callback (0xC000041D).
FIELD-3: uninstall left the 64-bit CLSID and the CTF\\TIP key registered,
because the native DLL was "unregistered" before WOW64 file-system
redirection was turned off, and the DLL's own TIP-key deletion had a typo.
"""
import re
from pathlib import Path

import pytest

WEASEL = Path(__file__).resolve().parents[2] / "weasel"


@pytest.fixture(scope="module")
def src():
    if not (WEASEL / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")

    def read(rel):
        return (WEASEL / rel).read_text(encoding="utf-8-sig")

    return read


def body(text, signature, indent=""):
    """The text from `signature` to the function's closing brace: the first
    line that is only `indent` + "}" (so not "} catch (...) {")."""
    i = text.index(signature)
    m = re.compile(r"^" + indent + r"}\r?$", re.M).search(text, i)
    assert m, signature
    return text[i:m.end()]


# ---------------------------------------------------------------- FIELD-2


def test_client_retry_never_writes_on_a_stale_handle(src):
    h = src("include/PipeChannel.h")
    send = body(h, "void _SendRequest(", indent="  ")
    assert "_Reconnect" not in send
    # Every write goes to the member hpipe, never to a saved copy.
    assert re.findall(r"_WritePipe\((\w+)", send) == ["hpipe", "hpipe"]
    assert "_ClosePipe(hpipe);" in send
    assert "_Reconnect" not in src("WeaselIPC/PipeChannel.cpp")


def test_handles_are_reset_before_close_and_never_pseudo(src):
    cpp = src("WeaselIPC/PipeChannel.cpp")
    for name in ("_FinalizePipe", "_ClosePipe"):
        fn = body(cpp, "void PipeChannelBase::%s(HANDLE& p)" % name)
        assert fn.index("p = INVALID_HANDLE_VALUE;") < fn.index("CloseHandle(h)"), name
        assert "_NoHandle(h)" in fn, name
    assert "h == INVALID_HANDLE_VALUE || h == NULL" in cpp
    move = body(cpp, "PipeChannelBase::PipeChannelBase(PipeChannelBase&& r)")
    assert "r.hpipe = INVALID_HANDLE_VALUE;" in move


def test_no_worker_thread_touches_the_tsf_object(src):
    tsf = src("WeaselTSF/WeaselTSF.cpp")
    ensure = body(tsf, "bool WeaselTSF::_EnsureServerConnected()")
    assert "std::thread" not in ensure and "this]" not in ensure
    assert "LaunchStartServiceAsync(" in ensure
    # FIELD-4: both the automatic start and the language bar's restart go
    # through one launcher that holds a DLL reference for its thread.
    launch = body(tsf, "static void LaunchServerAsyncImpl(")
    assert "GetModuleHandleExW" in launch and "CloseHandle(thread)" in launch
    for fn in ("void LaunchStartServiceAsync(", "void RestartServerAsync("):
        assert "LaunchServerAsyncImpl(dir, " in body(tsf, fn), fn
    assert "FreeLibraryAndExitThread" in body(tsf, "static DWORD WINAPI StartServiceThread(")
    assert "std::thread" not in src("WeaselTSF/LanguageBar.cpp")


def test_no_process_wide_exception_filter(src):
    assert "SetUnhandledExceptionFilter(" not in src("WeaselTSF/dllmain.cpp")


KEY_SINKS = ("OnTestKeyDown", "OnKeyDown", "OnTestKeyUp", "OnKeyUp")


def test_key_sinks_let_the_key_through_on_any_exception(src):
    sink = src("WeaselTSF/KeyEventSink.cpp")
    for name in KEY_SINKS:
        fn = body(sink, "STDAPI WeaselTSF::%s(" % name)
        assert re.search(r"BOOL\* pfEaten\) try \{", fn), name
        handler = fn[fn.rindex("} catch (...) {"):]
        assert "*pfEaten = FALSE;" in handler and "return S_OK;" in handler, name


GUARDED = {
    "WeaselTSF/KeyEventSink.cpp": ["STDAPI WeaselTSF::OnSetFocus(BOOL"],
    "WeaselTSF/ThreadMgrEventSink.cpp": ["STDAPI WeaselTSF::OnSetFocus("],
    "WeaselTSF/TextEditSink.cpp": ["STDAPI WeaselTSF::OnEndEdit(",
                                   "STDAPI WeaselTSF::OnLayoutChange("],
    "WeaselTSF/EditSession.cpp": ["STDAPI WeaselTSF::DoEditSession("],
    "WeaselTSF/Compartment.cpp": ["STDAPI CCompartmentEventSink::OnChange("],
    "WeaselTSF/WeaselTSF.cpp": ["STDAPI WeaselTSF::Deactivate(", "STDAPI WeaselTSF::ActivateEx(",
                                "STDMETHODIMP WeaselTSF::OnSetThreadFocus(",
                                "STDMETHODIMP WeaselTSF::OnKillThreadFocus(",
                                "STDMETHODIMP WeaselTSF::OnActivated("],
    "WeaselTSF/Server.cpp": ["STDAPI CClassFactory::CreateInstance(", "STDAPI DllGetClassObject(",
                             "STDAPI DllRegisterServer(", "STDAPI DllUnregisterServer("],
    "WeaselUI/WeaselPanel.cpp": ["VOID CALLBACK WeaselPanel::OnTimer("],
    "WeaselUI/WeaselUI.cpp": ["VOID CALLBACK UIImpl::OnTimer("],
}


def test_callbacks_catch_every_cpp_exception(src):
    for rel, sigs in GUARDED.items():
        text = src(rel)
        for sig in sigs:
            fn = body(text, sig)
            head = fn[:fn.index("{")]
            assert head.rstrip().endswith("try"), (rel, sig)
            assert "} catch (...) {" in fn, (rel, sig)
    comp = src("WeaselTSF/Composition.cpp")
    assert len(re.findall(r"::DoEditSession\(TfEditCookie ec\) try \{", comp)) == 5
    candidate = src("WeaselTSF/CandidateList.cpp")
    for name in ("Show", "GetCount", "GetString", "SetSelection", "Finalize", "Abort"):
        assert re.search(r"CCandidateList::%s\([^)]*\) try \{" % name, candidate), name
    panel = src("WeaselUI/WeaselPanel.h")
    assert "WNDPROC GetWindowProc() override { return GuardedWindowProc; }" in panel
    assert "catch (...)" in panel


# ---------------------------------------------------------------- FIELD-3


def test_native_dll_is_unregistered_with_redirection_off_before_delete(src):
    fn = body(src("WeaselSetup/imesetup.cpp"), "int uninstall_ime_file(")
    off = fn.index("Wow64DisableWow64FsRedirection")
    native = fn.index("func(imePath, false, true, false, silent)")
    assert off < native, "64-bit unregister must run with FS redirection off"
    assert fn.count("func(imePath, false, true, false, silent)") == 1
    # Before any file of the native DLL is deleted.
    for later in ("delete_file(imePathX64)", "delete_file(imePathARM64)"):
        assert native < fn.index(later), later
    assert native < fn.rindex("delete_file(imePath)")
    assert fn.index("Wow64RevertWow64FsRedirection") > fn.rindex("delete_file(imePath)")


def test_failed_unregistration_is_an_error(src):
    setup = src("WeaselSetup/imesetup.cpp")
    reg = body(setup, "int register_text_service(")
    assert "if (!started || exit_code != 0) {" in reg
    un = body(setup, "int uninstall(bool silent)")
    assert un.index("uninstall_ime_file(") < un.index("remove_text_service_keys()")
    assert re.search(r"if \(!remove_text_service_keys\(\)\)\s+retval \+= 1;", un)
    assert re.search(r"if \(retval\)\s+return 1;", un)


def test_direct_key_removal_touches_only_our_keys_in_both_views(src):
    setup = src("WeaselSetup/imesetup.cpp")
    keys = body(setup, "static bool remove_text_service_keys()")
    assert "StringFromGUID2(c_clsidTextService" in keys
    assert re.findall(r'L"(SOFTWARE[^"]*)"', keys) == [
        r"SOFTWARE\\Classes\\CLSID\\", r"SOFTWARE\\Microsoft\\CTF\\TIP\\"]
    assert "KEY_WOW64_64KEY" in keys and "KEY_WOW64_32KEY" in keys
    delete = body(setup, "static bool delete_own_hklm_key(")
    assert "HKEY_LOCAL_MACHINE, path.c_str()" in delete
    assert "RegDeleteTreeW(key, NULL)" in delete  # the opened key, not a parent


def test_old_copies_are_cleaned_and_locked_files_scheduled(src):
    setup = src("WeaselSetup/imesetup.cpp")
    old = body(setup, "static void remove_old_copies(")
    assert 'file + L".old." + std::to_wstring(i)' in old
    assert "MOVEFILE_DELAY_UNTIL_REBOOT" in old
    for fn in ("BOOL copy_file(", "BOOL delete_file("):
        assert "remove_old_copies(" in body(setup, fn), fn
    assert "MoveFileEx(file.c_str(), NULL, MOVEFILE_DELAY_UNTIL_REBOOT)" in body(setup, "BOOL delete_file(")


def test_dll_unregister_deletes_the_real_tip_key(src):
    reg = src("WeaselTSF/Register.cpp")
    assert not re.search(r'^static const char c_szTipKeyPrefix.*Microsft', reg, re.M)
    assert r'c_szTipKeyPrefix[] = "SOFTWARE\\Microsoft\\CTF\\TIP\\";' in reg
    un = body(reg, "BOOL UnregisterServer()")
    assert "RecurseDeleteKeyA(HKEY_LOCAL_MACHINE, tipKey)" in un
    server = body(src("WeaselTSF/Server.cpp"), "STDAPI DllUnregisterServer(")
    assert "return UnregisterServer() ? S_OK : E_FAIL;" in server
