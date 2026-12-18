import re
from pathlib import Path

from kaoke_dict import letters
from kaoke_dict.letters import LETTERS, VOWEL_FORMS, render_html, render_letters_dict
from kaoke_dict.romanize import INITIALS, _VOWELS, romanize_word

ROOT = Path(__file__).resolve().parents[2]


def headwords(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    body = text.split("\n...\n", 1)[1]
    return {line.split("\t")[0] for line in body.splitlines() if "\t" in line}


def test_consonant_codes_match_word_spelling():
    for l in LETTERS:
        if l.group == "consonant" and l.char != "ອ":
            assert l.codes == (INITIALS[l.char],), l.char
    assert len([l for l in LETTERS if l.group == "consonant"]) == 27


def test_vowel_and_tone_codes():
    by = {l.char: l.codes for l in LETTERS}
    assert by["ະ"] == ("a",) and by["ໄ"] == ("ai",) and by["ຽ"] == ("ia",)
    assert by["່"] == ("ek", "mai") and by["໙"] == ("kao", "lek")


def test_codes_are_lowercase_ascii_letters():
    assert all(re.fullmatch(r"[a-z]+", c) for l in LETTERS for c in l.codes)


def test_vowel_forms_follow_vowels_table():
    assert [v.code for v in VOWEL_FORMS] == [v[2] for v in _VOWELS]


def test_vowel_form_examples_are_dictionary_words_with_that_vowel():
    words = headwords("schema/lao_karaoke.dict.yaml")
    for v in VOWEL_FORMS:
        assert "◌" in v.form and v.example in words, v
        assert v.code in romanize_word(v.example).split(" ")[0], v


def test_letters_dict_lists_every_code_in_table_order():
    text = render_letters_dict("0.1.0")
    assert "name: lao_karaoke_letters" in text and "sort: original" in text
    rows = [line.split("\t") for line in text.split("...\n", 1)[1].splitlines() if "\t" in line]
    assert rows == [[l.char, "`" + c] for l in LETTERS for c in l.codes]


def test_generated_files_are_committed_and_current():
    assert letters.main(["--check"]) == 0


def test_page_is_offline_and_complete():
    html = render_html()
    assert '<html lang="lo">' in html and 'charset="utf-8"' in html
    assert "<script" not in html.lower() and "http:" not in html and "https:" not in html
    assert '"Phetsarath OT", "Noto Sans Lao", "Leelawadee UI", "Lao UI", sans-serif' in html
    assert "ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ – Kaoke Typing" in html
    for l in LETTERS:
        assert l.char in html and all(c in html for c in l.codes)
        assert all("`" + c in html for c in l.codes)
    for v in VOWEL_FORMS:
        assert v.form in html and v.example in html


def test_readme_block_is_generated():
    assert letters.main(["--check"]) == 0   # also covers KaokeTable.html and README block


def test_marks_are_shown_on_a_dotted_circle():
    html = render_html()
    for shown in ("◌ັ", "◌່", "◌໌", "◌ຼ", "◌ະ", "◌າ", "ເ◌", "ແ◌", "ໂ◌", "ໄ◌", "ໃ◌", "◌ຳ", "◌ຽ"):
        assert shown in html, shown
    assert "◌ກ" not in html and "◌໐" not in html
    h2_vowels = html.index("<h2>ສະຫຼະ ")
    h2_tones = html.index("<h2>ວັນນະຍຸດ ແລະ ເຄື່ອງໝາຍ ")
    h3_signs = html.index("<h3>ເຄື່ອງໝາຍສະຫຼະ ")
    assert h2_vowels < h3_signs < h2_tones
    md = letters.render_markdown()
    assert md.index("| Form | Code | Example |") < md.index("**Vowel signs**") < md.index("**Tone marks**")
