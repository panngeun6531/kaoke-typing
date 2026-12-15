import pytest

from kaoke_dict.build_dict import DictEntry, build_entries, load_counts, main, render_dict


def test_build_entries_weight_and_boost():
    e, skipped = build_entries({"ລາວ": 10}, {"ລາວ": 50, "ຂ້ອຍ": 99}, [])
    assert e == [DictEntry("ຂ້ອຍ", "khoi", 99), DictEntry("ລາວ", "lao", 50)] and skipped == []


def test_build_entries_skips_unromanizable():
    e, skipped = build_entries({"ຆາ": 5, "ລາວ": 3}, {}, [])
    assert [x.text for x in e] == ["ລາວ"] and skipped == ["ຆາ"]


def test_override_adds_alternate_code():
    e, _ = build_entries({"ຮັກ": 8}, {}, [("ຮັກ", "huk")])
    assert DictEntry("ຮັກ", "hak", 8) in e and DictEntry("ຮັກ", "huk", 8) in e


def test_short_a_word_gets_u_variant_at_quarter_weight():
    e, _ = build_entries({"ຮັກ": 353, "ຮາກ": 100, "ຮັກສາ": 3}, {}, [])
    assert DictEntry("ຮັກ", "hak", 353) in e and DictEntry("ຮັກ", "huk", 88) in e
    assert DictEntry("ຮັກສາ", "huk sa", 1) in e          # floor of 1
    assert [x.code for x in e if x.text == "ຮາກ"] == ["hak"]  # long a: no variant


def test_u_variant_not_duplicated_when_override_has_same_code():
    e, _ = build_entries({"ຮັກ": 8}, {}, [("ຮັກ", "huk")])
    assert sorted((x.code, x.weight) for x in e) == [("hak", 8), ("huk", 8)]


def test_override_for_unromanizable_word_not_skipped():
    e, skipped = build_entries({"ເຟສບຸກ": 0}, {}, [("ເຟສບຸກ", "fet buk")])
    assert e == [DictEntry("ເຟສບຸກ", "fet buk", 0)] and skipped == []


def test_render_dict_header_and_rows():
    out = render_dict([DictEntry("ລາວ", "lao", 50)], "2026.12.14")
    assert out.startswith("# Rime dictionary\n---\nname: lao_karaoke\nversion: \"2026.12.14\"\nsort: by_weight\n")
    assert "use_preset_vocabulary: false\n" in out
    assert out.endswith("...\n\nລາວ\tlao\t50\n")


def test_load_counts_floor(tmp_path):
    wc = tmp_path / "wc.tsv"
    wc.write_text("word\tcount\nລາວ\t10\nມິສ\t500\nຂ້ອຍ\t0\n", encoding="utf-8")
    wl = tmp_path / "wl.txt"
    wl.write_text("ລາວ\nຂ້ອຍ\nຮັກ\n", encoding="utf-8")
    c = load_counts(wc, wl)
    assert c["ລາວ"] == 10
    assert c["ຂ້ອຍ"] == 1      # wordlist word with count 0
    assert c["ມິສ"] == 1       # not in wordlist: noise
    assert c["ຮັກ"] == 1       # wordlist word absent from counts


def test_main_reports_frequent_skipped_words_on_stderr(tmp_path, capsys):
    src = tmp_path / "sources"
    src.mkdir()
    (src / "wordlist.txt").write_text("ລາວ\nຆາ\nຆີ\n", encoding="utf-8")
    (src / "word_counts.tsv").write_text(
        "word\tcount\nລາວ\t90\nຆາ\t60\nຆີ\t10\n", encoding="utf-8")
    (src / "chat_boost.tsv").write_text("word\tweight\n", encoding="utf-8")
    (src / "overrides.tsv").write_text("word\tcode\n", encoding="utf-8")
    out = tmp_path / "out.dict.yaml"

    assert main(["--out", str(out), "--version", "2026.12.14", "--sources", str(src)]) == 0

    err = capsys.readouterr().err
    assert err.splitlines() == ["skipped (count>=50): ຆາ\t60", "skipped: 2 words"]
    assert "ລາວ\tlao\t90\n" in out.read_text(encoding="utf-8")


def test_load_counts_bad_count_names_file_and_line(tmp_path):
    wc = tmp_path / "wc.tsv"
    wc.write_text("word\tcount\nລາວ\t10\nດີ\tabc\n", encoding="utf-8")
    wl = tmp_path / "wl.txt"
    wl.write_text("ລາວ\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"wc\.tsv:3"):
        load_counts(wc, wl)


def test_load_counts_requires_header(tmp_path):
    wc = tmp_path / "wc.tsv"
    wc.write_text("ລາວ\t10\n", encoding="utf-8")
    wl = tmp_path / "wl.txt"
    wl.write_text("ລາວ\n", encoding="utf-8")
    with pytest.raises(ValueError, match="header"):
        load_counts(wc, wl)


def test_load_counts_quote_char_does_not_swallow_tab(tmp_path):
    wc = tmp_path / "wc.tsv"
    wc.write_text('word\tcount\n"ລາວ\t10\nດີ\t7\n', encoding="utf-8")
    wl = tmp_path / "wl.txt"
    wl.write_text("ດີ\n", encoding="utf-8")
    assert load_counts(wc, wl)["ດີ"] == 7
