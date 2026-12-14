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
