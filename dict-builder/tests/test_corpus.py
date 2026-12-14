import bz2
from collections import Counter

from kaoke_dict.corpus import count_ngrams, count_targets, wiki_plaintext, word_counts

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


def test_count_ngrams_within_runs_only():
    c = count_ngrams([["ສະ", "ບາຍ", "ດີ"], ["ລາວ"]], max_n=2)
    assert c[("ສະ", "ບາຍ")] == 1 and c[("ດີ", "ລາວ")] == 0 and c[("ລາວ",)] == 1


def test_count_ngrams_respects_max_n():
    c = count_ngrams([["ສະ", "ບາຍ", "ດີ"]], max_n=2)
    assert ("ສະ", "ບາຍ", "ດີ") not in c and c[("ບາຍ", "ດີ")] == 1


def test_count_targets_counts_long_sequences_only_when_asked():
    runs = [["ກະ", "ຊວງ", "ສາ", "ທາ", "ລະ", "ນະ", "ສຸກ"], ["ກະ", "ຊວງ"]]
    target = ("ສາ", "ທາ", "ລະ", "ນະ", "ສຸກ")
    assert count_targets(runs, {target}) == Counter({target: 1})


def test_word_counts_uses_syllable_tuples():
    ng = Counter({("ສະ", "ບາຍ", "ດີ"): 5, ("ລາວ",): 7, ("ດີ",): 2})
    assert word_counts(["ສະບາຍດີ"], ng, min_single=3) == {"ສະບາຍດີ": 5, "ລາວ": 7}


def test_word_counts_normalizes_wordlist_entries():                    # Review Focus 1
    assert word_counts(["ຫລາຍ"], Counter({("ຫຼາຍ",): 4}), min_single=99) == {"ຫຼາຍ": 4}


def test_word_counts_skips_invalid_words():
    assert word_counts(["", "abc", "ດີໆ"], Counter(), min_single=99) == {}


def test_word_counts_skips_malformed_single_syllables():
    ng = Counter({("\u0eb5",): 50, ("ເ",): 50, ("ດີ",): 50})   # stray mark, lone lead vowel
    assert word_counts([], ng, min_single=3) == {"ດີ": 50}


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
