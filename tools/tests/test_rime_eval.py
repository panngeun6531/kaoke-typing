import os
import subprocess
import sys
from pathlib import Path

import pytest

from kaoke_dict.tsv_files import GoldenRow
from rime_eval import PRELUDE_FILES, REPO, prepare_workdir, top1_rate

TOOLS = Path(__file__).resolve().parent.parent
GOLDEN_HEADER = "input\texpected\tsource\tnote\n"


def _run_eval(*args: str) -> subprocess.CompletedProcess:
    """Run tools/rime_eval.py in a child process.

    main() finalizes librime when it ends; doing that in-process would kill
    the session-scoped ``rime`` fixture used by the other tests.
    """
    return subprocess.run(
        [sys.executable, str(TOOLS / "rime_eval.py"), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=600,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def _fake_eval(monkeypatch, menus):
    """rime_eval.main() with RimeSession and prepare_workdir faked (no librime)."""
    import rime_eval
    import rime_session

    class Fake:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def menu(self, word): return menus.get(word, [])

    monkeypatch.setattr(rime_session, "RimeSession", Fake)
    monkeypatch.setattr(rime_eval, "prepare_workdir", lambda *a, **k: None)
    return rime_eval


def _is_lao(text: str) -> bool:
    return bool(text) and all("຀" <= ch <= "໿" for ch in text)


FAKE_DEFAULT = ("# default.yaml\nschema_list:\n  - schema: luna_pinyin\n"
                "switcher:\n  hotkeys:\n    - F4\n")


def _fake_prelude(monkeypatch, cache):
    """Fill ``cache`` with tiny pinned stand-ins for the prelude files."""
    cache.mkdir(exist_ok=True)
    for name in PRELUDE_FILES:
        data = (FAKE_DEFAULT if name == "default.yaml" else f"# {name}\n").encode()
        (cache / name).write_bytes(data)
        _pin(monkeypatch, name, data)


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
    _fake_prelude(monkeypatch, cache)
    work = tmp_path / "work"
    prepare_workdir(schema, work, prelude_cache=cache)
    assert (work / "x.schema.yaml").read_text(encoding="utf-8") == "schema: {}\n"
    assert (work / "default.yaml").read_text(encoding="utf-8") == (
        "# default.yaml\nschema_list:\n  - schema: lao_karaoke\n"
        "switcher:\n  hotkeys: []\n")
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
@pytest.mark.parametrize("keys,expected", [
    ("hup", "ຮູບ"), ("luk", "ລູກ"), ("sung", "ສູງ"),
    ("jut", "ຈຸດ"), ("kum", "ກຸ່ມ"), ("sut", "ສຸດ"),
])
def test_u_words_beat_u_spelling_of_a_words(rime, keys, expected):
    # The u spelling is a low-weight extra code of ັ words only, so real
    # u-vowel words keep first place (ຮູບ over ຮັບ, ສູງ over ສ້າງ).
    assert rime.menu(keys)[0] == expected


@pytest.mark.rime
def test_r_cluster_with_and_without_r(rime):
    assert "ພຣະ" in rime.menu("phra")
    assert "ພຣະ" in rime.menu("pha")


@pytest.mark.rime
def test_khrit_in_menu(rime):
    assert "ຄຣິດ" in rime.menu("khrit")


@pytest.mark.rime
def test_learning_promotes_choice(rime):       # spec 5.5
    # Writes the user dict for "khao": no other test may type khao after this.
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


# -- --work guard and marker ---------------------------------------------------


def test_prepare_workdir_writes_marker(tmp_path, monkeypatch):
    schema = tmp_path / "schema"
    schema.mkdir()
    cache = tmp_path / "cache"
    _fake_prelude(monkeypatch, cache)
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


def test_main_refuses_unmarked_work_dir(tmp_path, capsys):
    # Returns before any RimeSession is created, so in-process is safe.
    from rime_eval import REPO, main

    work = tmp_path / "precious"
    work.mkdir()
    (work / "file.txt").write_text("keep", encoding="utf-8")
    assert main(["--golden", str(REPO / "tests" / "golden.tsv"), "--work", str(work)]) == 2
    assert (work / "file.txt").exists()
    err = capsys.readouterr().err
    assert "delete it yourself or pass a different --work" in err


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
    from rime_eval import PRELUDE_SHA256, fetch_prelude

    _no_network(monkeypatch)
    (tmp_path / "default.yaml").write_text("evil\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="default.yaml") as exc:
        fetch_prelude("default.yaml", tmp_path)
    assert PRELUDE_SHA256["default.yaml"] in str(exc.value)
    assert not (tmp_path / "default.yaml").exists()


def test_fetch_prelude_accepts_valid_cache_without_network(tmp_path, monkeypatch):
    import hashlib

    import rime_eval

    _no_network(monkeypatch)
    data = b"good\n"
    monkeypatch.setitem(rime_eval.PRELUDE_SHA256, "default.yaml", hashlib.sha256(data).hexdigest())
    (tmp_path / "default.yaml").write_bytes(data)
    assert rime_eval.fetch_prelude("default.yaml", tmp_path) == data


def test_fetch_prelude_rejects_bad_download(tmp_path, monkeypatch):
    import io
    import urllib.request

    import rime_eval

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"tampered"))
    with pytest.raises(RuntimeError, match="default.yaml"):
        rime_eval.fetch_prelude("default.yaml", tmp_path)
    assert not (tmp_path / "default.yaml").exists()


def test_cached_prelude_files_match_pinned_hashes():
    import hashlib

    from rime_eval import PRELUDE_CACHE, PRELUDE_SHA256

    for name, digest in PRELUDE_SHA256.items():
        f = PRELUDE_CACHE / name
        if f.is_file():
            assert hashlib.sha256(f.read_bytes()).hexdigest() == digest


# -- seed gate -----------------------------------------------------------------


def _golden(tmp_path, rows):
    golden = tmp_path / "g.tsv"
    golden.write_text(GOLDEN_HEADER + "".join(f"{i}\t{e}\t{s}\t\n" for i, e, s in rows),
                      encoding="utf-8")
    return golden


def _code(prefix: str, n: int) -> str:
    """A distinct golden input made of letters only (inputs must match [a-z']+)."""
    return prefix + chr(97 + n // 26) + chr(97 + n % 26)


def test_one_wrong_seed_row_fails_even_above_min_top1(tmp_path, monkeypatch, capsys):
    rows = [(_code("w", n), "ກ", "seed") for n in range(19)] + [("bad", "ຂ", "seed")]
    menus = {_code("w", n): ["ກ"] for n in range(19)} | {"bad": ["ກ"]}
    rime_eval = _fake_eval(monkeypatch, menus)
    args = ["--golden", str(_golden(tmp_path, rows)), "--work", str(tmp_path / "w")]
    assert rime_eval.main(args + ["--min-top1", "0.90"]) == 1       # 0.95 seed rate
    assert "FAIL: seed top-1 0.950 < 1.0" in capsys.readouterr().out
    assert rime_eval.main(args + ["--min-top1", "0.90", "--min-seed-top1", "0.90"]) == 0


def test_helper_rows_still_use_min_top1(tmp_path, monkeypatch, capsys):
    rows = [("s", "ກ", "seed")] + [(_code("h", n), "ກ", "helper") for n in range(200)]
    menus = {"s": ["ກ"]} | {_code("h", n): ["ກ"] if n >= 15 else ["ຂ"] for n in range(200)}
    rime_eval = _fake_eval(monkeypatch, menus)
    args = ["--golden", str(_golden(tmp_path, rows)), "--work", str(tmp_path / "w")]
    assert rime_eval.main(args + ["--min-top1", "0.90"]) == 0       # helper 0.925
    assert rime_eval.main(args + ["--min-top1", "0.95"]) == 1
    assert "FAIL: helper top-1 0.925 < 0.95" in capsys.readouterr().out


@pytest.mark.rime
def test_main_fails_when_one_seed_row_misses(tmp_path):
    seed = [r for r in (TOOLS.parent / "tests" / "golden.tsv").read_text(
        encoding="utf-8").splitlines()[1:] if r.split("\t")[2] == "seed"][:9]
    golden = tmp_path / "g.tsv"
    golden.write_text(GOLDEN_HEADER + "\n".join(seed) + "\nsabaidi\tກ\tseed\t\n",
                      encoding="utf-8")
    res = _run_eval("--golden", str(golden), "--work", str(tmp_path / "w"),
                    "--min-top1", "0.90")
    assert res.returncode == 1, res.stdout + res.stderr
    assert "seed: top-1 0.900 (9/10)" in res.stdout and "FAIL: seed" in res.stdout
    assert "::warning::helper rows: 0 (< 200); release gate not enforced" in res.stdout


# ---- letter mode (backtick) -------------------------------------------------

@pytest.mark.rime
def test_letter_mode_consonants(rime):
    assert rime.menu("`kh")[:2] == ["ຂ", "ຄ"]
    assert rime.first("`k") == "ກ"


@pytest.mark.rime
def test_letter_mode_vowels_tones_digits(rime):
    assert rime.menu("`a")[:3] == ["ະ", "ັ", "າ"]
    assert rime.menu("`mai")[:4] == ["່", "້", "໊", "໋"]
    assert rime.first("`ek") == "່" and rime.first("`kao") == "໙"


@pytest.mark.rime
def test_backtick_alone_lists_letters(rime):
    menu = rime.menu("`")
    assert len(menu) == 9 and menu[:3] == ["ກ", "ຂ", "ຄ"]   # table order, not code order


@pytest.mark.rime
def test_letter_mode_digit_selects(rime):
    assert rime.commit("`kh2") == "ຄ"


@pytest.mark.rime
def test_backtick_enter_and_escape(rime):
    assert rime.commit("`{Return}") == "`"
    rime.clear(); rime.simulate("`k{Escape}")
    assert not rime.is_composing() and rime.take_commit() == ""


@pytest.mark.rime
def test_shift_in_letter_mode_commits_code(rime):
    assert rime.commit("`kh{Shift_L}{Release+Shift_L}") == "`kh"


@pytest.mark.rime
def test_backspace_out_of_letter_mode(rime):
    assert rime.first("`k{BackSpace}{BackSpace}sabaidi") == "ສະບາຍດີ"


@pytest.mark.rime
def test_letters_are_not_learned(rime):
    before = rime.menu("k")
    for _ in range(3):
        rime.commit("`k1")
    assert rime.menu("k") == before
    assert not list((REPO / "rime-work" / "pytest").rglob("lao_karaoke_letters.userdb*"))


# ---- repeated backticks and a backtick after a word (final review I1, M1) ----

BACKTICK, RETURN, ESCAPE = ord("`"), 0xFF0D, 0xFF1B


def _keys(rime, text: str) -> list[bool]:
    """Send ``text`` key by key; the handled/passed-through flag of each key."""
    return [rime.process_key(ord(ch)) for ch in text]


@pytest.mark.rime
def test_two_backticks_then_enter_commit_two_backticks(rime):
    rime.clear()
    assert _keys(rime, "``") == [True, True]
    assert rime.is_composing() and rime.menu("``") == []
    rime.clear()
    _keys(rime, "``")
    assert rime.process_key(RETURN) is True
    assert rime.take_commit() == "``" and not rime.is_composing()


@pytest.mark.rime
def test_three_backticks_type_a_code_fence(rime):
    rime.clear()
    handled = _keys(rime, "```")
    assert handled == [True, True, False]       # the third key goes to the app
    assert rime.take_commit() == "``"           # the app adds the third backtick
    assert not rime.is_composing()
    assert rime.process_key(RETURN) is False    # the next Enter is a normal new line
    assert rime.take_commit() == ""


@pytest.mark.rime
def test_two_backticks_then_escape_clears(rime):
    rime.clear()
    _keys(rime, "``")
    assert rime.process_key(ESCAPE) is True
    assert not rime.is_composing() and rime.take_commit() == ""


@pytest.mark.rime
def test_second_backtick_after_a_letter_still_commits_a_letter(rime):
    # Not fixed on purpose: the spec uses Enter for a literal backtick.
    rime.clear()
    assert _keys(rime, "`a`") == [True, True, False]
    assert rime.take_commit() == "ະ"
    rime.clear()
    assert _keys(rime, "`kh`") == [True, True, True, False]
    assert rime.take_commit() == "ຂ"


@pytest.mark.rime
def test_letter_mode_unchanged_by_backtick_pattern(rime):
    assert rime.menu("`kh")[:2] == ["ຂ", "ຄ"]
    assert rime.commit("`kh2") == "ຄ"
    assert rime.commit("`{Return}") == "`"
    assert rime.first("sabaidi") == "ສະບາຍດີ"


@pytest.mark.rime
def test_backtick_right_after_a_word_is_typed_literally(rime):
    # Pinned (M1): the word commits and the backtick goes to the app; letter
    # mode does not start. Users finish the word with Space first.
    rime.clear()
    _keys(rime, "sabaidi")
    assert rime.process_key(BACKTICK) is False
    assert rime.take_commit() == "ສະບາຍດີ" and not rime.is_composing()
    rime.clear()
    _keys(rime, "sabaidi ")
    assert rime.take_commit() == "ສະບາຍດີ"
    assert rime.process_key(BACKTICK) is True and rime.is_composing()
