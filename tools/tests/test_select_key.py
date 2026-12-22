"""Select-key modes (Space / Enter / both) proved in real librime.

librime allows one engine per process, and the session fixture holds one, so
every mode runs tools/rime_keys.py in a subprocess.
"""

import json
from pathlib import Path
import subprocess
import sys

import pytest

TOOLS = Path(__file__).resolve().parent.parent
REPO = TOOLS.parent
LIBRIME = REPO / "librime"

SETTINGS = REPO / "tests" / "settings"
MARK = "  # kaoke-settings"

pytestmark = pytest.mark.skipif(not (LIBRIME / "dist" / "lib" / "rime.dll").is_file(),
                                reason="librime/ not found; run tools/get_librime.ps1")


def run_keys(tmp_path, custom, *seqs):
    cmd = [sys.executable, "-I", str(TOOLS / "rime_keys.py"), "--rime-dir", str(LIBRIME),
           "--work", str(tmp_path / "work")]
    if custom is not None:
        cmd += ["--custom", str(custom)]
    out = subprocess.run(cmd + list(seqs), capture_output=True, text=True, encoding="utf-8",
                         check=True, timeout=300).stdout
    return {r["keys"]: r for r in map(json.loads, out.splitlines())}


@pytest.fixture(scope="module")
def space(tmp_path_factory):
    return run_keys(tmp_path_factory.mktemp("space"), None,
                    "sabaidi{space}", "sabai{Return}", "sabaidi2")


@pytest.fixture(scope="module")
def enter(tmp_path_factory):
    return run_keys(tmp_path_factory.mktemp("enter"), SETTINGS / "select_key_enter.custom.yaml",
                    "sabaidi{Return}", "sabaidi{space}", "sabaidi{Shift_L}{Release+Shift_L}",
                    "`kh{Return}", "``{Return}", "sabaidi2", "sabaidi", "{space}", "ka", "ka{equal}", "sabaidi{Lock+space}",
                    "sabaidi{KP_Enter}", "sabaidi{Down}{Return}", "sabaidi{Down}{Return}{space}",
                    "sabaidi{Down}{Return}{Lock+space}", "sabaidi{Control+space}", "sabaidi{Alt+space}",
                    "sabaidi{Release+space}")


@pytest.fixture(scope="module")
def both(tmp_path_factory):
    return run_keys(tmp_path_factory.mktemp("both"), SETTINGS / "select_key_both.custom.yaml",
                    "sabaidi{Return}", "sabaidi{space}", "sabaidi{KP_Enter}")


def test_space_mode_is_todays_behaviour(space):
    assert space["sabaidi{space}"]["commit"] == "ສະບາຍດີ"
    assert space["sabai{Return}"]["commit"] == "sabai"


def test_space_mode_loads_no_lua(tmp_path):
    run_keys(tmp_path, None, "sabaidi")
    built = (tmp_path / "work" / "build" / "lao_karaoke.schema.yaml").read_text("utf-8")
    assert "lua_processor" not in built


def test_enter_mode(enter, space):
    assert enter["sabaidi{Return}"]["commit"] == "ສະບາຍດີ"
    assert enter["sabaidi{space}"]["commit"] == "sabaidi "
    assert enter["sabaidi{Shift_L}{Release+Shift_L}"]["commit"] == "sabaidi"
    assert enter["`kh{Return}"]["commit"] == "ຂ"
    assert enter["``{Return}"]["commit"] == "``"
    # digits are tone letters in this schema, not select keys: Enter mode must not change that
    assert enter["sabaidi2"]["commit"] == space["sabaidi2"]["commit"] == ""
    assert enter["sabaidi2"]["menu"] == space["sabaidi2"]["menu"] != enter["sabaidi"]["menu"]
    assert enter["{space}"]["handled"] is False
    assert enter["ka{equal}"]["menu"] != enter["ka"]["menu"]


def test_both_mode(both):
    assert both["sabaidi{Return}"]["commit"] == "ສະບາຍດີ"
    assert both["sabaidi{space}"]["commit"] == "ສະບາຍດີ"


def test_numpad_enter_selects(enter, both):
    assert enter["sabaidi{KP_Enter}"]["commit"] == "ສະບາຍດີ"
    assert both["sabaidi{KP_Enter}"]["commit"] == "ສະບາຍດີ"


def test_enter_mode_space_keeps_a_confirmed_prefix(enter):
    # Down + Enter confirms the shorter candidate ສະບາຍ (sabai) and leaves "di" open
    assert enter["sabaidi{Down}{Return}"]["commit"] == ""
    assert enter["sabaidi{Down}{Return}"]["menu"][0] == "ດີ"
    assert enter["sabaidi{Down}{Return}{space}"]["commit"] == "ສະບາຍdi "
    assert enter["sabaidi{Down}{Return}{Lock+space}"]["commit"] == "ສະບາຍdi "


@pytest.mark.parametrize("key", ["{Control+space}", "{Alt+space}", "{Release+space}"])
def test_enter_mode_space_with_other_modifiers_is_not_consumed(enter, key):
    r = enter["sabaidi" + key]
    assert r["handled"] is False and r["commit"] == ""
    assert r["menu"] == enter["sabaidi"]["menu"]


@pytest.mark.parametrize("name", ["select_key_enter", "select_key_both"])
def test_goldens_are_marked_utf8_lf(name):
    raw = (SETTINGS / f"{name}.custom.yaml").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw and raw.endswith(b"\n")
    for line in raw.decode("utf-8").splitlines():
        if line.strip() and line != "patch:" and line != '  "key_binder/bindings/+":':
            assert line.endswith(MARK) and not line.endswith(" " + MARK), line


def test_enter_mode_space_with_caps_lock(enter):
    assert enter["sabaidi{Lock+space}"]["commit"] == "sabaidi "


def test_rime_keys_refuses_to_wipe_the_repo(tmp_path):
    marker = REPO / "schema" / "lao_karaoke.schema.yaml"
    r = subprocess.run([sys.executable, "-I", str(TOOLS / "rime_keys.py"), "--rime-dir",
                        str(LIBRIME), "--work", str(REPO), "a"], capture_output=True, text=True)
    assert r.returncode == 2 and "will not be deleted" in r.stderr
    assert marker.is_file()


@pytest.mark.parametrize("token", ["{Bogus+space}", "{Nope}", "{Return"])
def test_rime_keys_unknown_token_is_a_clear_error(token):
    sys.path.insert(0, str(TOOLS))
    import rime_keys
    with pytest.raises(ValueError, match="Bogus|Nope|token"):
        rime_keys.key_code(token)
