import pytest


@pytest.mark.rime
def test_try_typing_prints_candidates(rime, capsys):
    import try_typing

    assert try_typing.main(["sabaidi"]) == 0
    assert "1.ສະບາຍດີ" in capsys.readouterr().out
