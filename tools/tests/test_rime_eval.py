import pytest

from kaoke_dict.tsv_files import GoldenRow
from rime_eval import PRELUDE_FILES, prepare_workdir, top1_rate


def _is_lao(text: str) -> bool:
    return bool(text) and all("຀" <= ch <= "໿" for ch in text)


def _pin(monkeypatch, name: str, data: bytes) -> None:
    import hashlib

    import rime_eval

    monkeypatch.setitem(rime_eval.PRELUDE_SHA256, name, hashlib.sha256(data).hexdigest())


# -- pure-Python units -------------------------------------------------------

def test_top1_rate():
    rows = [GoldenRow("a", "ກ", "seed", ""), GoldenRow("b", "ຂ", "seed", "")]
    assert top1_rate(rows, [["ກ", "x"], ["x", "ຂ"]]) == 0.5


def test_top1_rate_empty_menu_and_no_rows():
    assert top1_rate([GoldenRow("a", "ກ", "seed", "")], [[]]) == 0.0
    assert top1_rate([], []) == 0.0


def test_prepare_workdir_copies_schema_and_prelude(tmp_path, monkeypatch):
    schema = tmp_path / "schema"
    schema.mkdir()
    (schema / "x.schema.yaml").write_text("schema: {}\n", encoding="utf-8")
    cache = tmp_path / "cache"
    cache.mkdir()
    for name in PRELUDE_FILES:
        (cache / name).write_bytes(f"# {name}\n".encode())
        _pin(monkeypatch, name, f"# {name}\n".encode())
    work = tmp_path / "work"
    prepare_workdir(schema, work, prelude_cache=cache)
    assert (work / "x.schema.yaml").read_text(encoding="utf-8") == "schema: {}\n"
    assert (work / "default.yaml").read_text(encoding="utf-8") == "# default.yaml\n"
    assert {p.name for p in work.iterdir()} == {"x.schema.yaml", ".rime-eval-work", *PRELUDE_FILES}


# -- real librime (rime.dll) -------------------------------------------------


@pytest.mark.rime
def test_session_smoke(rime):
    menu = rime.menu("sabai")
    assert menu and all(_is_lao(c) for c in menu)


@pytest.mark.rime
def test_sabaidi_first(rime):
    assert rime.first("sabaidi") == "ສະບາຍດີ"


@pytest.mark.rime
def test_phrase_without_delimiters(rime):      # Review Focus 4
    assert rime.first("khoihakjao") == "ຂ້ອຍຮັກເຈົ້າ" and rime.first("kinkhao") == "ກິນເຂົ້າ"


@pytest.mark.rime
def test_manual_delimiter(rime):
    assert rime.first("kin'khao") == "ກິນເຂົ້າ"
    assert rime.first("sa'bai'di") == "ສະບາຍດີ"


@pytest.mark.rime
def test_leading_apostrophe_passes_through(rime):
    # "'" is only a delimiter: with nothing composed it is plain text for the app.
    rime.clear()
    assert rime.process_key(ord("'")) is False
    assert not rime.is_composing()


@pytest.mark.rime
def test_spelling_variants(rime):
    assert rime.first("gnang") == rime.first("nyang") == "ຫຍັງ"


@pytest.mark.rime
def test_chat_abbreviations(rime):
    assert rime.first("y") == "ຫຍັງ"
    assert rime.first("kj") == "ຂອບໃຈ"
    assert rime.first("sbd") == "ສະບາຍດີ"


@pytest.mark.rime
def test_speller_algebra_not_applied_to_abbreviations(rime):
    # abbrev/^([a-z]).+$/$1/ belongs to the main dictionary only: it must not
    # shorten the chat codes sbd/kj into s/k.
    assert "ສະບາຍດີ" not in rime.menu("s")
    assert "ຂອບໃຈ" not in rime.menu("k")


@pytest.mark.rime
def test_digit_selects_candidate(rime):        # Review Focus 5
    second = rime.menu("sabai")[1]
    assert rime.commit("sabai2") == second


@pytest.mark.rime
def test_enter_commits_raw(rime):
    assert rime.commit("sabai{Return}") == "sabai"


@pytest.mark.rime
def test_ascii_punctuation(rime):
    # No punctuator in the schema: after the raw commit RIME is idle and does
    # not handle ".", so the key reaches the application unchanged (the
    # in-process API has no application, so assert the pass-through).
    assert rime.commit("lao{Return}") == "lao"
    assert not rime.is_composing()
    assert rime.process_key(ord(".")) is False
    assert not rime.is_composing()
    assert rime.take_commit() == ""


@pytest.mark.rime
def test_punctuation_while_composing(rime):
    # express_editor commits the first candidate, then lets "." through.
    rime.clear()
    rime.simulate("lao")
    assert rime.process_key(ord(".")) is False
    assert rime.take_commit() == "ລາວ"
    assert not rime.is_composing()


@pytest.mark.rime
@pytest.mark.parametrize("shift", ["Shift_L", "Shift_R"])
def test_shift_commits_code(rime, shift):
    assert rime.commit(f"sabai{{{shift}}}{{Release+{shift}}}") == "sabai"


@pytest.mark.rime
def test_u_for_short_a(rime):                  # ັ is often typed as u in chat
    assert rime.menu("huk")[0] == "ຮັກ"
    assert rime.menu("khoihukjao")[0] == "ຂ້ອຍຮັກເຈົ້າ"


@pytest.mark.rime
def test_r_cluster_with_and_without_r(rime):
    assert "ພຣະ" in rime.menu("phra")
    assert "ພຣະ" in rime.menu("pha")


@pytest.mark.rime
def test_learning_promotes_choice(rime):       # spec 5.5; keep last: it writes the user dict
    second = rime.menu("khao")[1]
    for _ in range(3):
        rime.commit("khao2")
    assert rime.first("khao") == second


@pytest.mark.rime
@pytest.mark.parametrize("keys,expected", [
    ("baan", "ບ້ານ"),
    ("saam", "ສາມ"),
    ("sabaidee", "ສະບາຍດີ"),
    ("dee", "ດີ"),
])
def test_long_vowel_spellings(rime, keys, expected):   # spec 5.2: aa<->a, oo<->o
    assert rime.first(keys) == expected


@pytest.mark.rime
def test_menu_page_size_is_nine(rime):         # spec: at most 9 candidates per page
    assert len(rime.menu("k")) == 9


@pytest.mark.rime
def test_space_commits_first_candidate(rime):
    assert rime.commit("sabai ") == rime.first("sabai")


@pytest.mark.rime
def test_equal_key_pages_forward(rime):
    page1 = rime.menu("k")
    page2 = rime.menu("k=")
    assert page2 and page2 != page1 and not set(page1) & set(page2)


def test_prelude_is_pinned_to_a_commit():
    from rime_eval import PRELUDE_BASE_URL, PRELUDE_CACHE, PRELUDE_SHA
    assert len(PRELUDE_SHA) == 40 and "master" not in PRELUDE_BASE_URL
    assert PRELUDE_SHA in PRELUDE_BASE_URL and PRELUDE_SHA[:12] in str(PRELUDE_CACHE)


@pytest.mark.rime
def test_khrit_in_menu(rime):
    assert "ຄຣິດ" in rime.menu("khrit")


# -- --work guard and marker ---------------------------------------------------


def test_prepare_workdir_writes_marker(tmp_path, monkeypatch):
    schema = tmp_path / "schema"
    schema.mkdir()
    cache = tmp_path / "cache"
    cache.mkdir()
    for name in PRELUDE_FILES:
        (cache / name).write_bytes(b"#\n")
        _pin(monkeypatch, name, b"#\n")
    work = tmp_path / "work"
    prepare_workdir(schema, work, prelude_cache=cache)
    assert (work / ".rime-eval-work").is_file()


def test_work_guard_rejects_repo_root_and_ancestors(tmp_path):
    from rime_eval import REPO, work_dir_problem

    schema = REPO / "schema"
    assert work_dir_problem(REPO, schema)
    assert work_dir_problem(REPO.parent, schema)
    assert work_dir_problem(tmp_path, tmp_path / "x" / "schema")  # ancestor of schema


def test_work_guard_rejects_existing_dir_without_marker(tmp_path):
    from rime_eval import REPO, work_dir_problem

    work = tmp_path / "precious"
    work.mkdir()
    assert work_dir_problem(work, REPO / "schema")
    (work / ".rime-eval-work").write_text("", encoding="utf-8")
    assert work_dir_problem(work, REPO / "schema") is None
    assert work_dir_problem(tmp_path / "new", REPO / "schema") is None


def test_main_refuses_unmarked_work_dir(tmp_path):
    from rime_eval import REPO, main

    work = tmp_path / "precious"
    work.mkdir()
    (work / "file.txt").write_text("keep", encoding="utf-8")
    assert main(["--golden", str(REPO / "tests" / "golden.tsv"), "--work", str(work)]) == 2
    assert (work / "file.txt").exists()


# -- prelude hash verification -------------------------------------------------


def _no_network(monkeypatch):
    import urllib.request

    def boom(*a, **k):
        raise AssertionError("network must not be used")

    monkeypatch.setattr(urllib.request, "urlopen", boom)


def test_prelude_sha256_covers_every_file():
    from rime_eval import PRELUDE_SHA256

    assert set(PRELUDE_SHA256) == set(PRELUDE_FILES)
    assert all(len(h) == 64 and h == h.lower() for h in PRELUDE_SHA256.values())


def test_fetch_prelude_rejects_tampered_cache_and_deletes_it(tmp_path, monkeypatch):
    from rime_eval import PRELUDE_SHA256, _fetch_prelude

    _no_network(monkeypatch)
    (tmp_path / "default.yaml").write_text("evil\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="default.yaml") as exc:
        _fetch_prelude("default.yaml", tmp_path)
    assert PRELUDE_SHA256["default.yaml"] in str(exc.value)
    assert not (tmp_path / "default.yaml").exists()


def test_fetch_prelude_accepts_valid_cache_without_network(tmp_path, monkeypatch):
    import hashlib

    import rime_eval

    _no_network(monkeypatch)
    data = b"good\n"
    monkeypatch.setitem(rime_eval.PRELUDE_SHA256, "default.yaml", hashlib.sha256(data).hexdigest())
    (tmp_path / "default.yaml").write_bytes(data)
    assert rime_eval._fetch_prelude("default.yaml", tmp_path) == data


def test_fetch_prelude_rejects_bad_download(tmp_path, monkeypatch):
    import io
    import urllib.request

    import rime_eval

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"tampered"))
    with pytest.raises(RuntimeError, match="default.yaml"):
        rime_eval._fetch_prelude("default.yaml", tmp_path)
    assert not (tmp_path / "default.yaml").exists()


def test_cached_prelude_files_match_pinned_hashes():
    import hashlib

    from rime_eval import PRELUDE_CACHE, PRELUDE_SHA256

    for name, digest in PRELUDE_SHA256.items():
        f = PRELUDE_CACHE / name
        if f.is_file():
            assert hashlib.sha256(f.read_bytes()).hexdigest() == digest


# -- seed gate -----------------------------------------------------------------


@pytest.mark.rime
def test_main_fails_when_seed_rate_below_threshold(rime, tmp_path, capsys):
    from rime_eval import main

    golden = tmp_path / "g.tsv"
    golden.write_text("input\texpected\tsource\tnote\nsabaidi\tກ\tseed\t\n", encoding="utf-8")
    code = main(["--golden", str(golden), "--work", str(tmp_path / "w")])
    out = capsys.readouterr().out
    assert code == 1 and "FAIL: seed" in out
    assert "::warning::helper rows: 0 (< 200); release gate not enforced" in out
