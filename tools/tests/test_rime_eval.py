import pytest

from kaoke_dict.tsv_files import GoldenRow
from rime_eval import PRELUDE_FILES, prepare_workdir, top1_rate


def _is_lao(text: str) -> bool:
    return bool(text) and all("຀" <= ch <= "໿" for ch in text)


# -- pure-Python units -------------------------------------------------------

def test_top1_rate():
    rows = [GoldenRow("a", "ກ", "seed", ""), GoldenRow("b", "ຂ", "seed", "")]
    assert top1_rate(rows, [["ກ", "x"], ["x", "ຂ"]]) == 0.5


def test_top1_rate_empty_menu_and_no_rows():
    assert top1_rate([GoldenRow("a", "ກ", "seed", "")], [[]]) == 0.0
    assert top1_rate([], []) == 0.0


def test_prepare_workdir_copies_schema_and_prelude(tmp_path):
    schema = tmp_path / "schema"
    schema.mkdir()
    (schema / "x.schema.yaml").write_text("schema: {}\n", encoding="utf-8")
    cache = tmp_path / "cache"
    cache.mkdir()
    for name in PRELUDE_FILES:
        (cache / name).write_text(f"# {name}\n", encoding="utf-8")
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


def test_prepare_workdir_writes_marker(tmp_path):
    schema = tmp_path / "schema"
    schema.mkdir()
    cache = tmp_path / "cache"
    cache.mkdir()
    for name in PRELUDE_FILES:
        (cache / name).write_text("#\n", encoding="utf-8")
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
