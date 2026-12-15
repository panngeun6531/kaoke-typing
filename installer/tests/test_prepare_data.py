import hashlib
import io
import urllib.request
from pathlib import Path

import pytest

import prelude
import prepare_data
import rime_eval

REPO = Path(__file__).resolve().parents[2]
SCHEMA_FILES = {
    "lao_karaoke.schema.yaml",
    "lao_karaoke.dict.yaml",
    "lao_karaoke_abbrev.schema.yaml",
    "lao_karaoke_abbrev.dict.yaml",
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
)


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
    if with_custom:
        (d / "default.custom.yaml").write_text("patch: {}\n", encoding="utf-8")
    return d


def test_prepare_copies_required_files(tmp_path, monkeypatch):
    out = tmp_path / "out"
    written = prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    names = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    assert SCHEMA_FILES | {"default.yaml", "key_bindings.yaml", "punctuation.yaml"} <= names
    assert {"licenses/LICENSE", "licenses/LICENSES.md"} <= names
    assert any(n.startswith("licenses/licenses/") for n in names)  # dict-builder/sources/licenses/*
    assert {p.resolve() for p in written} == {p.resolve() for p in out.rglob("*") if p.is_file()}


def test_default_yaml_schema_list_only_lao(tmp_path, monkeypatch):
    out = tmp_path / "out"
    prepare_data.prepare(out, _schema_dir(tmp_path), _prelude_dir(tmp_path, monkeypatch))
    text = (out / "default.yaml").read_text(encoding="utf-8")
    assert text == FAKE_DEFAULT.replace(
        "  - schema: luna_pinyin\n  - schema: cangjie5\n", "  - schema: lao_karaoke\n")
    assert "# header comment" in text and "# switcher comment" in text


def test_make_default_yaml_fails_loudly_without_schema_list():
    with pytest.raises(ValueError, match="schema_list"):
        prelude.make_default_yaml("config_version: '0.50'\nswitcher: {}\n")
    with pytest.raises(ValueError, match="schema_list"):
        prelude.make_default_yaml("schema_list:\n  - schema: a\nschema_list:\n  - schema: b\n")


def test_make_default_yaml_keeps_crlf_and_list_at_eof():
    out = prelude.make_default_yaml("a: 1\r\nschema_list:\r\n  - schema: x\r\n")
    assert out == "a: 1\r\nschema_list:\r\n  - schema: lao_karaoke\r\n"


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
        prelude._fetch_prelude("default.yaml", tmp_path)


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
    assert {p.name for p in (REPO / "schema").iterdir()} == SCHEMA_FILES
