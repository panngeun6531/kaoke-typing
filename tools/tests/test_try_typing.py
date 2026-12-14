import pytest


@pytest.mark.rime
def test_try_typing_prints_candidates(rime, capsys):
    import try_typing

    assert try_typing.main(["sabaidi"]) == 0
    assert "1.ສະບາຍດີ" in capsys.readouterr().out


def _fake_session(monkeypatch, menus):
    import try_typing

    class Fake:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def menu(self, word): return menus.get(word, [])

    monkeypatch.setattr(try_typing, "RimeSession", Fake)
    monkeypatch.setattr(try_typing, "prepare_workdir", lambda *a, **k: None)
    return try_typing


def test_empty_menu_prints_no_candidates(monkeypatch, capsys):
    tt = _fake_session(monkeypatch, {})
    assert tt.main(["zzz"]) == 0
    assert "zzz          -> (no candidates)" in capsys.readouterr().out


@pytest.mark.parametrize("exc", [EOFError, KeyboardInterrupt])
def test_interactive_loop_exits_cleanly_on_eof_and_ctrl_c(monkeypatch, exc):
    tt = _fake_session(monkeypatch, {})

    def raiser(prompt=""):
        raise exc

    monkeypatch.setattr("builtins.input", raiser)
    assert tt.main([]) == 0
