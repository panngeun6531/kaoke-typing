import re

import pytest

from kaoke_dict.romanize import UnsupportedLao, romanize_syllable, romanize_word, u_variant


@pytest.mark.parametrize("word,code", [
    ("ສະບາຍດີ", "sa bai di"), ("ຂອບໃຈ", "khop jai"), ("ຫຍັງ", "nyang"), ("ຮັກ", "hak"),
    ("ເຈົ້າ", "jao"), ("ລາວ", "lao"), ("ຂ້ອຍ", "khoi"), ("ເມືອງ", "mueang"),
    ("ໂຮງຮຽນ", "hong hian"), ("ຄວາມ", "khuam"), ("ແມ່ນ", "maen"), ("ບໍ່", "bo"),
    ("ກິນເຂົ້າ", "kin khao"), ("ປະເທດລາວ", "pa thet lao"), ("ໜ້າ", "na"), ("ຫຼາຍ", "lai"),
    ("ເປັນ", "pen"), ("ຕົວ", "tua"), ("ແລ້ວ", "laeo"), ("ຂຽວ", "khiao"), ("ນ້ຳ", "nam"),
])
def test_romanize_word(word, code):
    assert romanize_word(word) == code


def test_old_form_same_code():
    assert romanize_word("ຫນ້າ") == romanize_word("ໜ້າ")


@pytest.mark.parametrize("bad", ["ຆາ", "\u0ec8ກາ", "ກາ1"])  # Review Focus 3
def test_unsupported_raises(bad):
    with pytest.raises(UnsupportedLao):
        romanize_word(bad)


def test_output_charset():
    assert re.fullmatch(r"[a-z]+( [a-z]+)*", romanize_word("ຂ້ອຍຮັກເຈົ້າ"))


# Beyond the brief: one case per remaining table entry and the rulings.
@pytest.mark.parametrize("syl,code", [
    ("ກະ", "ka"), ("ງາ", "nga"), ("ຫງາ", "nga"), ("ຊາ", "sa"), ("ຍາ", "nya"),
    ("ຖາ", "tha"), ("ຜາ", "pha"), ("ພາ", "pha"), ("ຝາ", "fa"), ("ຟາ", "fa"),
    ("ໝາ", "ma"), ("ຢາ", "ya"), ("ຣາ", "la"), ("ວາ", "va"), ("ຫວາ", "va"),
    ("ອາ", "a"), ("ສິບ", "sip"), ("ສຶກ", "suek"), ("ຮູ້", "hu"), ("ຄືນ", "khuen"),
    ("ເອ", "e"), ("ແກ", "kae"), ("ໂຕ", "to"), ("ກົດ", "kot"), ("ກອງ", "kong"),
    ("ເກາະ", "ko"), ("ຄັອມ", "khom"), ("ເກີນ", "koen"), ("ເກິດ", "koet"),
    ("ເມຍ", "mia"), ("ເຮືອ", "huea"), ("ສ່ວນ", "suan"), ("ໃຫ້", "hai"),
    ("ໄປ", "pai"), ("ຄຳ", "kham"), ("ກໍ", "ko"), ("ໂລກ", "lok"),
    ("ຫວຍ", "huai"), ("ຫວານ", "van"), ("ຂວາ", "khua"), ("ແຂວງ", "khuaeng"),
    ("ແມວ", "maeo"), ("ເປັນ", "pen"), ("ຫຍ້າ", "nya"), ("ຈັນທ໌", "jan"),
])
def test_romanize_syllable(syl, code):
    assert romanize_syllable(syl) == code


@pytest.mark.parametrize("bad", ["ລ", "ຆ", "\u0ec8ກາ", "", "ເ", "ເຟສ"])
def test_romanize_syllable_unsupported(bad):
    with pytest.raises(UnsupportedLao):
        romanize_syllable(bad)


def test_unsupported_is_value_error():
    assert issubclass(UnsupportedLao, ValueError)


# Consonant + ຣ onsets: the first consonant's initial followed by "r".
@pytest.mark.parametrize("word,code", [
    ("ພຣະ", "phra"), ("ຝຣັ່ງ", "frang"), ("ໂປຣແກຣມ", "pro kraem"),
    ("ຄຣິດ", "khrit"),  # brief's ຄຣິສ ends in loanword final ສ, still unsupported
    ("ພຣະເຈົ້າ", "phra jao"), ("ອາຟຣິກາ", "a fri ka"), ("ຕຣີ", "tri"),
    ("ບຣູໄນ", "bru nai"), ("ດຣາມ", "dram"), ("ສຣ້າງ", "srang"), ("ກຣີກ", "krik"),
    ("ທຣາຍ", "thrai"), ("ຂຣາ", "khra"), ("ໄຕຣປິດົກ", "trai pi dok"),
])
def test_romanize_r_clusters(word, code):
    assert romanize_word(word) == code


def test_lone_ro_is_still_l():
    assert romanize_word("ຣາ") == "la"


def test_pathological_input_is_unsupported_not_recursion_error():
    with pytest.raises(UnsupportedLao):
        romanize_word("ແກວງ" * 2000)


# Short-a (ັ) syllables may also be typed with u in chat: ຮັກ -> huk.
@pytest.mark.parametrize("word,variant", [
    ("ຮັກ", "huk"),
    ("ຮັກສາ", "huk sa"),        # only the ັ syllable changes
    ("ສາລັບ", "sa lup"),
    ("ພຣັກ", "phruk"),
    ("ຂ້ອຍຮັກເຈົ້າ", "khoi huk jao"),
    ("ຮາກ", None),              # long າ + final
    ("ຄຳ", None),               # ຳ
    ("ເປັນ", None),             # ເ-ັ
    ("ແຂັງ", None),             # ແ-ັ
    ("ຄັອມ", None),             # ັອ
    ("ຄວັນ", None),             # ັ after medial ວ (khuan) is left alone
    ("ລາວ", None),
])
def test_u_variant(word, variant):
    assert u_variant(word) == variant


def test_u_variant_unsupported_raises():
    with pytest.raises(UnsupportedLao):
        u_variant("ຆັກ")
