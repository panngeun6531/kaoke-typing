from pathlib import Path

import pytest

from kaoke_dict.tsv_files import (
    GoldenRow,
    TsvError,
    load_boost,
    load_golden,
    load_overrides,
)

HEADER = "input\texpected\tsource\tnote\n"


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_load_golden_skips_comments_and_reads_rows(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "# c\n\nsabaidi\tສະບາຍດີ\tseed\t\n")
    assert load_golden(p) == [GoldenRow("sabaidi", "ສະບາຍດີ", "seed", "")]


def test_golden_rejects_non_ascii_input(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "ສະບາຍ\tສະບາຍ\tseed\t\n")
    with pytest.raises(TsvError, match=r"g\.tsv:2"):
        load_golden(p)


def test_golden_rejects_non_lao_expected(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "sabai\tsabai\tseed\t\n")
    with pytest.raises(TsvError, match=r"g\.tsv:2"):
        load_golden(p)


def test_golden_rejects_unknown_source(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "sabai\tສະບາຍ\tweb\t\n")
    with pytest.raises(TsvError, match=r"g\.tsv:2"):
        load_golden(p)


def test_golden_rejects_bad_header(tmp_path):
    p = write(tmp_path, "g.tsv", "a\tb\n")
    with pytest.raises(TsvError, match=r"g\.tsv:1"):
        load_golden(p)


def test_load_boost_parses_int_weights(tmp_path):
    p = write(tmp_path, "b.tsv", "word\tweight\nຂ້ອຍ\t500000\n")
    assert load_boost(p) == {"ຂ້ອຍ": 500000}


def test_load_boost_rejects_bad_weight(tmp_path):
    p = write(tmp_path, "b.tsv", "word\tweight\nຂ້ອຍ\tabc\n")
    with pytest.raises(TsvError, match=r"b\.tsv:2"):
        load_boost(p)


def test_load_overrides_reads_pairs(tmp_path):
    p = write(tmp_path, "o.tsv", "word\tcode\nຮັກ\thuk\n")
    assert load_overrides(p) == [("ຮັກ", "huk")]


def test_load_overrides_accepts_multi_syllable_code(tmp_path):
    p = write(tmp_path, "o.tsv", "word\tcode\nສະບາຍດີ\tsa bai di\n")
    assert load_overrides(p) == [("ສະບາຍດີ", "sa bai di")]


@pytest.mark.parametrize("code", ["huk'x", "Huk", "sa  bai"])
def test_load_overrides_rejects_non_dict_codes(tmp_path, code):
    p = write(tmp_path, "o.tsv", f"word\tcode\nຮັກ\t{code}\n")
    with pytest.raises(TsvError, match=r"o\.tsv:2"):
        load_overrides(p)


def test_repo_golden_file_is_valid():
    repo = Path(__file__).resolve().parents[2]
    rows = load_golden(repo / "tests" / "golden.tsv")
    assert len(rows) >= 17


def test_golden_loads_utf8_bom(tmp_path):
    p = tmp_path / "g.tsv"
    p.write_bytes(b"\xef\xbb\xbf" + (HEADER + "sabaidi\tສະບາຍດີ\thelper\t\n").encode("utf-8"))
    assert load_golden(p) == [GoldenRow("sabaidi", "ສະບາຍດີ", "helper", "")]


@pytest.mark.parametrize("codec", ["utf-16-le", "utf-16-be"])
def test_golden_loads_utf16_bom(tmp_path, codec):
    bom = b"\xff\xfe" if codec == "utf-16-le" else b"\xfe\xff"
    text = HEADER.replace("\n", "\r\n") + "sabaidi\tສະບາຍດີ\thelper\t\r\n"
    p = tmp_path / "g.tsv"
    p.write_bytes(bom + text.encode(codec))
    assert load_golden(p) == [GoldenRow("sabaidi", "ສະບາຍດີ", "helper", "")]


def test_undecodable_bytes_raise_tsverror(tmp_path):
    p = tmp_path / "bad.tsv"
    p.write_bytes(b"input\texpected\tsource\tnote\n\xff\xfa\x80\n")
    with pytest.raises(TsvError, match=r"bad\.tsv.*Google Sheets.*Tab-separated"):
        load_golden(p)


def test_cells_are_stripped(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + " sabaidi \t ສະບາຍດີ \t helper \t note \n")
    assert load_golden(p) == [GoldenRow("sabaidi", "ສະບາຍດີ", "helper", "note")]


def test_golden_expected_is_normalized(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "na\tຫນ້າ\thelper\t\n")
    assert load_golden(p)[0].expected == "ໜ້າ"


def test_boost_and_overrides_words_are_normalized(tmp_path):
    b = write(tmp_path, "b.tsv", "word\tweight\nຫນ້າ\t5\n")
    o = write(tmp_path, "o.tsv", "word\tcode\nຫນ້າ\tna\n")
    assert load_boost(b) == {"ໜ້າ": 5}
    assert load_overrides(o) == [("ໜ້າ", "na")]


# ໆ, ຯ and Lao digits are in the Lao block but never inside a dictionary word.
@pytest.mark.parametrize("word", ["ຫຼາຍໆ", "ຯລຯ", "ກາ໑", "໒໐"])
def test_boost_rejects_non_syllable_lao(tmp_path, word):
    p = write(tmp_path, "b.tsv", f"word\tweight\nລາວ\t5\n{word}\t5\n")
    with pytest.raises(TsvError, match=r"b\.tsv:3"):
        load_boost(p)


@pytest.mark.parametrize("word", ["ຫຼາຍໆ", "ຯລຯ", "ກາ໑", "໒໐"])
def test_overrides_rejects_non_syllable_lao(tmp_path, word):
    p = write(tmp_path, "o.tsv", f"word\tcode\nລາວ\tlao\n{word}\tlai\n")
    with pytest.raises(TsvError, match=r"o\.tsv:3"):
        load_overrides(p)


@pytest.mark.parametrize("code", ["sa  bai", "Sa bai", "sa bai1"])
def test_overrides_rejects_malformed_code(tmp_path, code):
    p = write(tmp_path, "o.tsv", f"word\tcode\nລາວ\t{code}\n")
    with pytest.raises(TsvError, match=r"o\.tsv:2"):
        load_overrides(p)


def test_dict_code_rejects_trailing_newline():
    # load_overrides strips cells, so the regex is the only guard: fullmatch, not $.
    from kaoke_dict.tsv_files import _DICT_CODE_RE
    assert _DICT_CODE_RE.fullmatch("sa bai")
    assert not _DICT_CODE_RE.fullmatch("sa bai\n")


@pytest.mark.parametrize("content", ["", "\n# only a comment\n"])
def test_empty_or_headerless_file_is_tsv_error(tmp_path, content):
    p = write(tmp_path, "g.tsv", content)
    with pytest.raises(TsvError, match="header"):
        load_golden(p)


def test_load_golden_accepts_iteration_mark(tmp_path):
    p = write(tmp_path, "g.tsv", HEADER + "laiilai\tຫຼາຍໆ\tseed\t\n")
    assert load_golden(p)[0].expected == "ຫຼາຍໆ"
