import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent


@pytest.mark.rime
def test_try_typing_prints_candidates():
    # A child process: main() finalizes librime, which would kill the
    # session-scoped ``rime`` fixture if it ran in-process.
    res = subprocess.run(
        [sys.executable, str(TOOLS / "try_typing.py"), "sabaidi"],
        capture_output=True, text=True, encoding="utf-8", timeout=600,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert res.returncode == 0, res.stdout + res.stderr
    assert "1.ສະບາຍດີ" in res.stdout


def test_missing_librime_prints_hint(tmp_path, monkeypatch, capsys):
    import try_typing

    def boom(*a, **k):
        raise AssertionError("must not prepare a work dir without librime")

    monkeypatch.setattr(try_typing, "LIBRIME", tmp_path / "librime")
    monkeypatch.setattr(try_typing, "prepare_workdir", boom)
    assert try_typing.main(["sabaidi"]) == 1
    err = capsys.readouterr().err.strip()
    assert "\n" not in err
    assert "powershell -ExecutionPolicy Bypass -File tools/get_librime.ps1" in err


def _fake_session(monkeypatch, menus, tmp_path):
    import try_typing

    class Fake:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def menu(self, word): return menus.get(word, [])

    dll = tmp_path / "librime" / "dist" / "lib" / "rime.dll"
    dll.parent.mkdir(parents=True)
    dll.write_bytes(b"")
    monkeypatch.setattr(try_typing, "LIBRIME", tmp_path / "librime")
    monkeypatch.setattr(try_typing, "RimeSession", Fake)
    monkeypatch.setattr(try_typing, "prepare_workdir", lambda *a, **k: None)
    return try_typing


def test_empty_menu_prints_no_candidates(monkeypatch, capsys, tmp_path):
    tt = _fake_session(monkeypatch, {}, tmp_path)
    assert tt.main(["zzz"]) == 0
    assert "zzz          -> (no candidates)" in capsys.readouterr().out


@pytest.mark.parametrize("exc", [EOFError, KeyboardInterrupt])
def test_interactive_loop_exits_cleanly_on_eof_and_ctrl_c(monkeypatch, exc, tmp_path):
    tt = _fake_session(monkeypatch, {}, tmp_path)

    def raiser(prompt=""):
        raise exc

    monkeypatch.setattr("builtins.input", raiser)
    assert tt.main([]) == 0
