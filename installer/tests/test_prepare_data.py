import hashlib
import io
import re
import urllib.request
from pathlib import Path

import pytest
import yaml

import prelude
import prepare_data
import rime_eval

REPO = Path(__file__).resolve().parents[2]
SCHEMA_FILES = {
    "lao_karaoke.schema.yaml",
    "lao_karaoke.dict.yaml",
    "lao_karaoke_abbrev.schema.yaml",
    "lao_karaoke_abbrev.dict.yaml",
    "lao_karaoke_letters.schema.yaml",
    "lao_karaoke_letters.dict.yaml",
}
FAKE_DEFAULT = (
    "# header comment\n"
    "config_version: '0.50'\n"
    "\n"
    "schema_list:\n"
    "  - schema: luna_pinyin\n"
    "  - schema: cangjie5\n"
    "\n"
    "# switcher comment\n"
    "switcher:\n"
    "  caption: x\n"
    "  hotkeys:\n"
    "    - Control+grave\n"
    "    - F4\n"
    "  save_options:\n"
    "    - full_shape\n"
    "\n"
    "menu:\n"
    "  page_size: 5\n"
)


FAKE_WEASEL_YAML = 'config_version: "0.22"\nstyle:\n  font_face: "Phetsarath OT, Leelawadee UI"\n'
REAL_WEASEL_YAML = prepare_data.WEASEL_YAML


@pytest.fixture(autouse=True)
def _fake_weasel_yaml(tmp_path, monkeypatch):
    """Tests do not depend on the weasel/ submodule being checked out."""
    path = tmp_path / "fork" / "weasel.yaml"
    path.parent.mkdir()
    path.write_text(FAKE_WEASEL_YAML, encoding="utf-8")
    monkeypatch.setattr(prepare_data, "WEASEL_YAML", path)
    return path


def _prelude_dir(tmp_path, monkeypatch, default=FAKE_DEFAULT):
    d = tmp_path / "prelude"
    d.mkdir()
    for name in prelude.PRELUDE_FILES:
        data = (default if name == "default.yaml" else f"# {name}\n").encode()
        (d / name).write_bytes(data)
        monkeypatch.setitem(prelude.PRELUDE_SHA256, name, hashlib.sha256(data).hexdigest())
    return d


def _schema_dir(tmp_path, with_custom=False):
    d = tmp_path / "schema"
    d.mkdir()
    for n in SCHEMA_FILES:
        (d / n).write_text(f"# {n}\n", encoding="utf-8")
    (d / "lua").mkdir()
    (d / "lua" / "kaoke_space.lua").write_text("-- lua\n", encoding="utf-8")
    if with_custom:
        (d / "default.custom.yaml").write_text("patch: {}\n", encoding="utf-8")
    return d


def test_prepare_copies_required_files(tmp_path, monkeypatch):
    out = tmp_path / "out"
    written = prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    names = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    assert SCHEMA_FILES | {"default.yaml", "key_bindings.yaml", "punctuation.yaml",
                           "weasel.yaml"} <= names
    assert "lua/kaoke_space.lua" in names
    assert {"licenses/LICENSE", "licenses/LICENSES.md"} <= names
    assert any(n.startswith("licenses/licenses/") for n in names)  # dict-builder/sources/licenses/*
    assert {p.resolve() for p in written} == {p.resolve() for p in out.rglob("*") if p.is_file()}


def test_default_yaml_schema_list_only_lao(tmp_path, monkeypatch):
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    text = (out / "default.yaml").read_text(encoding="utf-8")
    assert text == FAKE_DEFAULT.replace(
        "  - schema: luna_pinyin\n  - schema: cangjie5\n", "  - schema: lao_karaoke\n").replace(
        "  hotkeys:\n    - Control+grave\n    - F4\n", "  hotkeys: []\n")
    assert "# header comment" in text and "# switcher comment" in text


def test_make_default_yaml_fails_loudly_without_schema_list():
    with pytest.raises(ValueError, match="schema_list"):
        prelude.make_default_yaml("config_version: '0.50'\nswitcher: {}\n")
    with pytest.raises(ValueError, match="schema_list"):
        prelude.make_default_yaml("schema_list:\n  - schema: a\nschema_list:\n  - schema: b\n")


def test_make_default_yaml_keeps_crlf_and_list_at_eof():
    out = prelude.make_default_yaml("switcher:\r\n  hotkeys:\r\n  - F4\r\n"
                                    "a: 1\r\nschema_list:\r\n  - schema: x\r\n")
    assert out == ("switcher:\r\n  hotkeys: []\r\n"
                   "a: 1\r\nschema_list:\r\n  - schema: lao_karaoke\r\n")


SWITCHER_OK = "schema_list:\n  - schema: a\n"


@pytest.mark.parametrize("switcher, found", [
    ("", "'switcher:' block, found 0"),
    ("switcher:\n  caption: x\n", "'switcher/hotkeys:' list, found 0"),
    ("switcher:\n  hotkeys: [F4]\n", "'switcher/hotkeys:' list, found 0"),
    ("switcher:\n  hotkeys:\n    - F4\n  hotkeys:\n    - F4\n", "'switcher/hotkeys:' list, found 2"),
    ("switcher:\n  hotkeys:\n    - F4\nswitcher:\n  hotkeys:\n    - F4\n", "'switcher:' block, found 2"),
    ("menu:\n  hotkeys:\n    - F4\n", "'switcher:' block, found 0"),
])
def test_make_default_yaml_fails_loudly_without_switcher_hotkeys(switcher, found):
    """T3: never ship a default.yaml whose switcher hotkeys were not cleared."""
    with pytest.raises(ValueError, match=re.escape(found)):
        prelude.make_default_yaml(SWITCHER_OK + switcher)


def test_real_prelude_default_yaml_has_no_switcher_hotkeys():
    """T3: on the pinned rime-prelude file, F4 / Control+grave / Control+Shift+grave
    no longer open RIME's schema menu, and nothing else in the file changes."""
    cached = prelude.PRELUDE_CACHE / "default.yaml"
    if not cached.is_file():
        pytest.skip("pinned rime-prelude not cached (tools/rime_eval.py fetches it)")
    data = cached.read_bytes()
    prelude.check_prelude("default.yaml", data)
    original = yaml.safe_load(data.decode("utf-8"))
    assert original["switcher"]["hotkeys"]  # the pin still binds the keys
    out = prelude.make_default_yaml(data.decode("utf-8"))
    parsed = yaml.safe_load(out)
    assert parsed["switcher"]["hotkeys"] == []
    assert parsed["schema_list"] == [{"schema": "lao_karaoke"}]
    original["switcher"].pop("hotkeys")
    parsed["switcher"].pop("hotkeys")
    original.pop("schema_list")
    parsed.pop("schema_list")
    assert parsed == original


def test_never_ships_default_custom_yaml(tmp_path, monkeypatch):
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path, with_custom=True),
                         _prelude_dir(tmp_path, monkeypatch))
    assert not list(out.rglob("default.custom.yaml"))
    assert not (REPO / "schema" / "default.custom.yaml").exists()


def test_prelude_sha_matches_rime_eval():
    assert prepare_data.PRELUDE_SHA is rime_eval.PRELUDE_SHA is prelude.PRELUDE_SHA
    assert prepare_data.PRELUDE_SHA256 is rime_eval.PRELUDE_SHA256 is prelude.PRELUDE_SHA256


def test_rejects_tampered_prelude(tmp_path, monkeypatch):
    d = _prelude_dir(tmp_path, monkeypatch)
    (d / "key_bindings.yaml").write_text("evil\n", encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(RuntimeError, match="key_bindings.yaml"):
        prepare_data.prepare(out, _schema_dir(tmp_path), d)
    assert not list(out.rglob("key_bindings.yaml"))


def test_rejects_tampered_download(tmp_path, monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"evil"))
    with pytest.raises(RuntimeError, match="default.yaml"):
        prelude.fetch_prelude("default.yaml", tmp_path)


def test_rime_eval_uses_generated_default_yaml(tmp_path, monkeypatch):
    d = _prelude_dir(tmp_path, monkeypatch)
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), d)
    work = tmp_path / "work"
    rime_eval.prepare_workdir(tmp_path / "schema",
                              work, prelude_cache=d)
    assert (work / "default.yaml").read_bytes() == (out / "default.yaml").read_bytes()
    assert b"lao_karaoke" in (work / "default.yaml").read_bytes()


def test_repo_schema_dir_has_no_default_custom():
    assert "default.custom.yaml" not in {p.name for p in (REPO / "schema").iterdir()}


@pytest.mark.parametrize("missing", sorted(SCHEMA_FILES))
def test_prepare_requires_every_schema_file(tmp_path, monkeypatch, missing):
    schema = _schema_dir(tmp_path)
    (schema / missing).unlink()
    out = tmp_path / "out"
    with pytest.raises(FileNotFoundError, match=missing):
        prepare_data.prepare(out, schema, _prelude_dir(tmp_path, monkeypatch))
    assert not out.exists()


def test_prepare_copies_weasel_yaml(tmp_path, monkeypatch, _fake_weasel_yaml):
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    assert (out / "weasel.yaml").read_bytes() == _fake_weasel_yaml.read_bytes()


def test_prepare_takes_weasel_yaml_argument(tmp_path, monkeypatch):
    other = tmp_path / "other.yaml"
    other.write_text("style: {}\n", encoding="utf-8")
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch),
                         weasel_yaml=other)
    assert (out / "weasel.yaml").read_text(encoding="utf-8") == "style: {}\n"


def test_prepare_requires_weasel_yaml(tmp_path, monkeypatch, _fake_weasel_yaml):
    _fake_weasel_yaml.unlink()
    out = tmp_path / "out"
    with pytest.raises(FileNotFoundError, match="weasel.yaml"):
        prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    assert not out.exists()


def test_prepare_cleans_its_own_previous_output(tmp_path, monkeypatch):
    out = tmp_path / "out"
    schema, prel = _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch)
    prepare_data.prepare(out, schema, prel)
    (out / "stale.yaml").write_text("old\n", encoding="utf-8")
    (out / "licenses" / "stale.txt").write_text("old\n", encoding="utf-8")
    prepare_data.prepare(out, schema, prel)
    assert not (out / "stale.yaml").exists()
    assert not (out / "licenses" / "stale.txt").exists()
    assert (out / "lao_karaoke.dict.yaml").is_file()


def test_prepare_uses_an_existing_empty_dir(tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    assert (out / "default.yaml").is_file()


def test_prepare_refuses_to_wipe_a_foreign_dir(tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    (out / "precious.txt").write_text("keep me\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="refusing"):
        prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    assert (out / "precious.txt").read_text(encoding="utf-8") == "keep me\n"
    assert sorted(p.name for p in out.iterdir()) == ["precious.txt"]


def test_marker_is_not_installer_data(tmp_path, monkeypatch):
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    assert (out / prepare_data.OUT_MARKER).is_file()
    assert prepare_data.OUT_MARKER.startswith(".")  # kaoke.nsi excludes it (/x)


def test_prelude_helpers_are_public():
    assert prelude.check_prelude is prepare_data.check_prelude is rime_eval.check_prelude
    assert prelude.fetch_prelude is prepare_data.fetch_prelude is rime_eval.fetch_prelude
    assert not hasattr(prelude, "_check_prelude") and not hasattr(prelude, "_fetch_prelude")


def test_repo_weasel_yaml_uses_lao_fonts():
    if not REAL_WEASEL_YAML.is_file():
        pytest.skip("weasel/ submodule not checked out")
    import re

    # Upstream weasel.yaml has tabs PyYAML rejects (yaml-cpp accepts them).
    text = REAL_WEASEL_YAML.read_text(encoding="utf-8")
    style = text[text.index("\nstyle:"):]
    for key in ("font_face", "label_font_face", "comment_font_face"):
        m = re.search(rf"^  {key}:[ \t]*(.*?)[ \t]*$", style, re.MULTILINE)
        assert m and m.group(1) == '"Phetsarath OT, Leelawadee UI, Lao UI"', key


THIRD_PARTY = {"NOTICE.txt", "librime-LICENSE.txt", "Boost-LICENSE_1_0.txt",
               "WinSparkle-COPYING.txt", "WinSparkle-expat-COPYING.txt",
               "rime-prelude-LICENSE.txt",
               # inside rime.dll and WinSparkle.dll (Task 7 m5, fix wave I3)
               "yaml-cpp-LICENSE.txt",
               "leveldb-LICENSE.txt",
               "glog-COPYING.txt",
               "marisa-trie-COPYING.txt",
               "OpenCC-LICENSE.txt",
               "RapidJSON-license.txt",
               "darts-clone-COPYING.txt",
               "librime-lua-LICENSE.txt",
               "Lua-LICENSE.txt",
               "librime-predict-LICENSE.txt",
               "wxWidgets-licence.txt",
               "OpenSSL-LICENSE.txt",
               "ed25519-license.txt",
}


def test_repo_has_third_party_licences():
    names = {p.name for p in prepare_data.THIRD_PARTY.iterdir() if p.is_file()}
    assert THIRD_PARTY <= names
    assert "MIT" in (prepare_data.THIRD_PARTY / "NOTICE.txt").read_text(encoding="utf-8")
    assert "Boost Software License - Version 1.0" in (
        prepare_data.THIRD_PARTY / "Boost-LICENSE_1_0.txt").read_text(encoding="utf-8")


def test_prepare_ships_third_party_licences(tmp_path, monkeypatch):
    out = tmp_path / "out"
    written = prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    names = {p.relative_to(out).as_posix() for p in written}
    assert {f"licenses/third_party/{n}" for n in THIRD_PARTY} <= names
    for n in THIRD_PARTY:
        assert ((out / "licenses" / "third_party" / n).read_bytes()
                == (prepare_data.THIRD_PARTY / n).read_bytes())


def test_notice_names_every_licence_file_and_the_lua_in_rime_dll():
    """NOTICE.txt points at each licence file it relies on, and lists what
    rime.dll contains (Lua 5.4.7 through librime-lua, I3) and what
    WinSparkle.dll contains."""
    notice = (prepare_data.THIRD_PARTY / "NOTICE.txt").read_text(encoding="utf-8")
    for n in THIRD_PARTY - {"NOTICE.txt"}:
        assert n in notice, n
    for name in ("yaml-cpp", "LevelDB", "glog", "marisa-trie", "OpenCC", "Lua 5.4.7",
                 "librime-lua", "librime-predict", "librime-octagram", "wxWidgets", "OpenSSL",
                 "Expat", "ed25519", "Uncertainty"):
        assert name in notice, name
    assert "Copyright (C) 1994-2024 Lua.org, PUC-Rio." in (
        prepare_data.THIRD_PARTY / "Lua-LICENSE.txt").read_text(encoding="utf-8")
    assert "Apache License" in (prepare_data.THIRD_PARTY / "OpenCC-LICENSE.txt").read_text(
        encoding="utf-8")


def test_prepare_requires_the_lua_processor(tmp_path, monkeypatch):
    schema = _schema_dir(tmp_path)
    (schema / "lua" / "kaoke_space.lua").unlink()
    with pytest.raises(FileNotFoundError, match="kaoke_space.lua"):
        prepare_data.prepare(tmp_path / "out", schema, _prelude_dir(tmp_path, monkeypatch))


def test_prepare_refuses_unlisted_lua(tmp_path, monkeypatch):
    schema = _schema_dir(tmp_path)
    (schema / "lua" / "rime.lua").write_text("-- auto-run by librime-lua\n", encoding="utf-8")
    with pytest.raises(ValueError, match="rime.lua"):
        prepare_data.prepare(tmp_path / "out", schema, _prelude_dir(tmp_path, monkeypatch))
    assert prepare_data.SHIPPED_LUA == ("kaoke_space.lua",)
    assert rime_eval.SHIPPED_LUA is prepare_data.SHIPPED_LUA


def test_workdir_copies_only_allowlisted_lua(tmp_path, monkeypatch):
    schema = _schema_dir(tmp_path)
    (schema / "lua" / "rime.lua").write_text("-- x\n", encoding="utf-8")
    cache = _prelude_dir(tmp_path, monkeypatch)
    rime_eval.prepare_workdir(schema, tmp_path / "work", prelude_cache=cache)
    assert sorted(p.name for p in (tmp_path / "work" / "lua").iterdir()) == ["kaoke_space.lua"]
