import bz2

from kaoke_dict.corpus import count_words, wiki_plaintext

_DUMP = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/" xml:lang="lo">
  <siteinfo><sitename>Wikipedia</sitename></siteinfo>
  <page>
    <title>ລາວ</title>
    <ns>0</ns>
    <id>1</id>
    <revision><id>10</id><text bytes="1">ລາວ {{x}} [[ວຽງຈັນ|ນະຄອນ]]&lt;ref&gt;r&lt;/ref&gt;</text></revision>
  </page>
  <page>
    <title>ແມ່ແບບ:x</title>
    <ns>10</ns>
    <id>2</id>
    <revision><id>11</id><text bytes="1">ບໍ່ນັບ</text></revision>
  </page>
</mediawiki>
"""


def _write_dump(path, xml: str):
    with bz2.open(path, "wt", encoding="utf-8") as f:
        f.write(xml)
    return path


def test_count_words_counts_standalone_syllables_only():
    runs = [["ປະ", "ເທດ", "ລາວ"], ["ປະ"]]
    assert count_words(runs, ["ປະເທດ", "ລາວ"], min_single=1) == {
        "ປະເທດ": 1, "ລາວ": 1, "ປະ": 1}


def test_count_words_longest_match_wins():
    got = count_words([["ສະ", "ບາຍ", "ດີ"]], ["ສະບາຍ", "ສະບາຍດີ"], min_single=99)
    assert got == {"ສະບາຍດີ": 1, "ສະບາຍ": 0}


def test_count_words_never_matches_across_runs():
    got = count_words([["ສະ", "ບາຍ"], ["ດີ"]], ["ສະບາຍດີ"], min_single=99)
    assert got == {"ສະບາຍດີ": 0}


def test_count_words_respects_max_len():
    runs = [["ສາ", "ທາ", "ລະ", "ນະ", "ສຸກ"]]
    assert count_words(runs, ["ສາທາລະນະສຸກ"], max_len=4, min_single=99) == {"ສາທາລະນະສຸກ": 0}
    assert count_words(runs, ["ສາທາລະນະສຸກ"], max_len=5, min_single=99) == {"ສາທາລະນະສຸກ": 1}


def test_count_words_normalizes_wordlist_entries():                    # Review Focus 1
    assert count_words([["ຫຼາຍ"]], ["ຫລາຍ"], min_single=99) == {"ຫຼາຍ": 1}


def test_count_words_skips_invalid_words():
    assert count_words([], ["", "abc", "ດີໆ"], min_single=99) == {}


def test_count_words_min_single_filters_non_wordlist_tokens():
    runs = [["ດີ", "ດີ", "ໄປ", "ລາວ"]]
    assert count_words(runs, ["ລາວ"], min_single=2) == {"ລາວ": 1, "ດີ": 2}


def test_count_words_skips_malformed_single_syllables():
    runs = [["\u0eb5", "ເ", "ດີ"]] * 3   # stray mark, lone lead vowel
    assert count_words(runs, [], min_single=3) == {"ດີ": 3}


def test_wiki_plaintext_strips_markup(tmp_path):
    p = _write_dump(tmp_path / "lo.xml.bz2", _DUMP)
    assert list(wiki_plaintext(p)) == ["ລາວ  ນະຄອນ"]   # ns≠0 ต้องถูกข้าม


def test_wiki_plaintext_strips_nested_templates_and_tables(tmp_path):
    body = (
        "ກ {{a|{{b}}}} ຂ\n{| class=x\n| ຕາຕະລາງ\n|}\nຄ [[ງ]] "
        "&lt;ref name=&quot;n&quot;/&gt;ຈ&lt;!-- ບັນທຶກ --&gt;"
    )
    xml = _DUMP.replace(
        "ລາວ {{x}} [[ວຽງຈັນ|ນະຄອນ]]&lt;ref&gt;r&lt;/ref&gt;", body)
    p = _write_dump(tmp_path / "lo.xml.bz2", xml)
    text = list(wiki_plaintext(p))[0]
    for gone in ("{", "}", "ຕາຕະລາງ", "ບັນທຶກ", "[", "ref"):
        assert gone not in text
    assert "ກ" in text and "ຂ" in text and "ຄ ງ ຈ" in text


def test_ref_regex_does_not_match_references_tag():
    from kaoke_dict.corpus import _REF_RE
    assert _REF_RE.sub("", "a<references/>b") == "a<references/>b"
    assert _REF_RE.sub("", "a<ref name=x>y</ref>b<ref/>c") == "abc"
