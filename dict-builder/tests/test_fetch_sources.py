import urllib.error
import urllib.request

import pytest

from kaoke_dict import fetch_sources
from kaoke_dict.fetch_sources import (
    longest_word,
    merge_wordlists,
    parse_csv_column,
    parse_text_list,
    write_counts,
)


def test_parse_text_list_skips_comments_blanks_and_bom():
    assert parse_text_list("\ufeff# licence\n\nລາວ\n ດີ \n") == ["ລາວ", "ດີ"]


def test_parse_csv_column_reads_one_column():
    text = "ID,LaoWord,English\n1,ກະ,estimate\n2,\"ກິນ\",\"eat, dine\"\n"
    assert parse_csv_column(text, "LaoWord") == ["ກະ", "ກິນ"]


def test_merge_wordlists_normalizes_dedupes_and_drops_non_words():
    merged = merge_wordlists([["ຫລາຍ", "ດີ", "abc"], ["ຫຼາຍ", "ດີໆ", "ສາຍແອວ (ຜູ້ຍິງ)", "ກິນ"]])
    assert merged == sorted(["ຫຼາຍ", "ດີ", "ກິນ"])


def test_write_counts_sorts_by_count_then_word(tmp_path):
    p = tmp_path / "word_counts.tsv"
    write_counts(p, {"ດີ": 2, "ລາວ": 7, "ກິນ": 2, "ໄປ": 0})
    assert p.read_bytes().decode("utf-8") == "word\tcount\nລາວ\t7\nກິນ\t2\nດີ\t2\nໄປ\t0\n"


def test_longest_word_counts_syllables_of_valid_words_only():
    assert longest_word(["ລາວ", "ສາທາລະນະລັດ", "abc abc abc abc abc abc"]) == 5
    assert longest_word([]) == 1


def test_parse_csv_column_missing_column_raises():
    with pytest.raises(ValueError, match="LaoWord"):
        parse_csv_column("ID,Other\n1,x\n", "LaoWord")


def test_download_does_not_retry_http_4xx_and_cleans_part(tmp_path, monkeypatch):
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(1)
        raise urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(fetch_sources.time, "sleep", lambda s: None)
    dest = tmp_path / "f.bin"
    with pytest.raises(urllib.error.HTTPError):
        fetch_sources.download("http://x", dest)
    assert len(calls) == 1
    assert not list(tmp_path.glob("*.part"))


def test_download_removes_part_after_final_failure(tmp_path, monkeypatch):
    class Broken:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self, n=-1):
            raise ConnectionResetError("boom")

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: Broken())
    monkeypatch.setattr(fetch_sources.time, "sleep", lambda s: None)
    with pytest.raises(OSError):
        fetch_sources.download("http://x", tmp_path / "f.bin", retries=2)
    assert not list(tmp_path.glob("*.part"))
