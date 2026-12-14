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


@pytest.mark.parametrize("code", ["huk'x", "Huk", "sa  bai", " sa"])
def test_load_overrides_rejects_non_dict_codes(tmp_path, code):
    p = write(tmp_path, "o.tsv", f"word\tcode\nຮັກ\t{code}\n")
    with pytest.raises(TsvError, match=r"o\.tsv:2"):
        load_overrides(p)


def test_repo_golden_file_is_valid():
    repo = Path(__file__).resolve().parents[2]
    rows = load_golden(repo / "tests" / "golden.tsv")
    assert len(rows) >= 17
