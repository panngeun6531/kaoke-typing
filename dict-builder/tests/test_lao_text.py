import pytest

from kaoke_dict.lao_text import is_lao_word, normalize, segment, syllables


@pytest.mark.parametrize("word,expected", [
    ("ສະບາຍດີ", ["ສະ", "ບາຍ", "ດີ"]),
    ("ຂອບໃຈ", ["ຂອບ", "ໃຈ"]),
    ("ຫຍັງ", ["ຫຍັງ"]),
    ("ເຈົ້າ", ["ເຈົ້າ"]),
    ("ຂ້ອຍຮັກເຈົ້າ", ["ຂ້ອຍ", "ຮັກ", "ເຈົ້າ"]),
    ("ໂຮງຮຽນ", ["ໂຮງ", "ຮຽນ"]),
    ("ປະເທດລາວ", ["ປະ", "ເທດ", "ລາວ"]),
    ("ເມືອງ", ["ເມືອງ"]),
    ("ຄວາມ", ["ຄວາມ"]),
    ("ກວ່າ", ["ກວ່າ"]),
    ("ໄປຫາ", ["ໄປ", "ຫາ"]),
    ("ສາມາດ", ["ສາ", "ມາດ"]),
    ("ກິນເຂົ້າ", ["ກິນ", "ເຂົ້າ"]),
    ("ຕົວ", ["ຕົວ"]),
    ("ແລ້ວ", ["ແລ້ວ"]),
    ("ຫຼາຍ", ["ຫຼາຍ"]),
])
def test_syllables(word, expected):
    assert syllables(word) == expected


# Boundary cases beyond the brief, common in running text.
@pytest.mark.parametrize("word,expected", [
    ("ມາບອກ", ["ມາ", "ບອກ"]),          # ບ starts ບອກ, not a final of ມາ
    ("ທີ່ນອນ", ["ທີ່", "ນອນ"]),
    ("ການອອກ", ["ການ", "ອອກ"]),
    ("ດີກວ່າ", ["ດີ", "ກວ່າ"]),         # ກວ cluster wins after an open vowel
    ("ບອກວ່າ", ["ບອກ", "ວ່າ"]),         # ບອ- needs a final, so ກ stays
    ("ຄິດວ່າ", ["ຄິດ", "ວ່າ"]),
    ("ສ່ວນ", ["ສ່ວນ"]),                # ວ as vowel carrier
    ("ຈຳນວນ", ["ຈຳ", "ນວນ"]),
    ("ເມື່ອຍ", ["ເມື່ອຍ"]),
    ("ໄຫວ", ["ໄຫວ"]),
    ("ຫວານ", ["ຫວານ"]),
    ("ຫວຍ", ["ຫວຍ"]),
    ("ຫ້ວຍ", ["ຫ້ວຍ"]),
    ("ບໍ່ມີ", ["ບໍ່", "ມີ"]),
    ("ເກາະ", ["ເກາະ"]),
    ("ນ້ຳຕົກ", ["ນ້ຳ", "ຕົກ"]),
    ("ແຂວງວຽງຈັນ", ["ແຂວງ", "ວຽງ", "ຈັນ"]),  # ຂວ cluster under a lead vowel
    ("ແກວ່ງ", ["ແກວ່ງ"]),
    ("ແມວນອນ", ["ແມວ", "ນອນ"]),          # ...but ວ is a final here
    ("ແມວກິນ", ["ແມວ", "ກິນ"]),
    ("ໄກວ", ["ໄກວ"]),
    ("ໄປວັດ", ["ໄປ", "ວັດ"]),
    ("ເຟສບຸກ", ["ເຟສ", "ບຸກ"]),          # loanword final, not a bare ສ
    ("ເວັບໄຊທ໌", ["ເວັບ", "ໄຊທ໌"]),      # silenced consonant stays attached
    ("ສປປ", ["ສ", "ປ", "ປ"]),             # abbreviation: bare consonants
    # final ກ before ວ: keep it as a final after short vowels, before ວັ,
    # and in common ກ-final words; the ກວ cluster wins only after open vowels
    ("ທຸກວັນ", ["ທຸກ", "ວັນ"]),
    ("ທຸກວັນນີ້", ["ທຸກ", "ວັນ", "ນີ້"]),
    ("ຮູ້ສຶກວ່າ", ["ຮູ້", "ສຶກ", "ວ່າ"]),
    ("ນຶກວ່າ", ["ນຶກ", "ວ່າ"]),
    ("ຫາກວ່າ", ["ຫາກ", "ວ່າ"]),
    ("ຈາກວ່າ", ["ຈາກ", "ວ່າ"]),
    ("ລູກວ່າ", ["ລູກ", "ວ່າ"]),
    ("ຊ້າກວ່າ", ["ຊ້າ", "ກວ່າ"]),
    ("ປີກວ່າ", ["ປີ", "ກວ່າ"]),
])
def test_syllables_running_text(word, expected):
    assert syllables(word) == expected


def test_normalize_old_forms():
    # ນໍ້າ is ນ + U+0ECD + U+0EC9 + U+0EB2 (tone between nikhahit and aa).
    old = "ຫນ\u0ec9\u0eb2 ຫມ\u0eb2 ຫລ\u0eb2ຍ ນ\u0ecd\u0ec9\u0eb2 ທ\u0ecd\u0eb2"
    new = "\u0edc\u0ec9\u0eb2 \u0edd\u0eb2 ຫ\u0ebc\u0eb2ຍ ນ\u0ec9\u0eb3 ທ\u0eb3"
    assert normalize(old) == new


def test_normalize_strips_zero_width():
    assert normalize("ລ\u0eb2\u200bວ") == "ລ\u0eb2ວ"
    assert normalize("\ufeffລ\u200c\u0eb2\u200dວ") == "ລ\u0eb2ວ"


def test_normalize_reorders_tone_after_vowel():
    # tone typed before an above/below vowel moves after it
    assert normalize("ກ\u0ec9\u0eb4") == "ກ\u0eb4\u0ec9"
    # tone typed before nikhahit + aa, and after am
    assert normalize("ນ\u0ec9\u0ecd\u0eb2") == "ນ\u0ec9\u0eb3"
    assert normalize("ນ\u0eb3\u0ec9") == "ນ\u0ec9\u0eb3"


def test_normalize_double_e_to_ae():
    assert normalize("\u0ec0\u0ec0ລ\u0ec9ວ") == "\u0ec1ລ\u0ec9ວ"


def test_segment_mixed_text():
    assert segment("ຂ້ອຍ love ລາວ 123 ສະບາຍດີໆ ຯລຯ") == [
        ["ຂ້ອຍ"], ["ລາວ"], ["ສະ", "ບາຍ", "ດີ"], ["ລ"],
    ]


def test_segment_lao_digits_separate_runs():
    assert segment("ລາວ໑໒ດີ") == [["ລາວ"], ["ດີ"]]


def test_segment_zero_width_breaks_runs():
    # U+200B / U+200C mark word breaks in Lao web text
    assert segment("ສະບາຍດີ\u200bຂ້ອຍ") == [["ສະ", "ບາຍ", "ດີ"], ["ຂ້ອຍ"]]
    assert segment("ທຸກ\u200cວັນ") == [["ທຸກ"], ["ວັນ"]]
    assert segment("ທຸກ\u200bວັນ") == [["ທຸກ"], ["ວັນ"]]


def test_segment_old_and_new_forms_equal():
    assert segment("ຫລາຍ") == segment("ຫຼາຍ")


def test_syllables_rejects_non_lao():
    with pytest.raises(ValueError):
        syllables("ລາວ1")


def test_is_lao_word():
    assert is_lao_word("ລາວ")
    assert not is_lao_word("")
    assert not is_lao_word("ລາວ1")
    assert not is_lao_word("ດີໆ")


@pytest.mark.parametrize("word,expected", [
    ("ພຣະເຈົ້າ", ["ພຣະ", "ເຈົ້າ"]),
    ("ໂປຣແກຣມ", ["ໂປຣ", "ແກຣມ"]),
    ("ຝຣັ່ງ", ["ຝຣັ່ງ"]),
    ("ອາຟຣິກາ", ["ອາ", "ຟຣິ", "ກາ"]),   # ຟ starts the cluster, not a final of ອາ
    ("ສະຕຣີມ", ["ສະ", "ຕຣີມ"]),
    ("ນິວຕຣອນ", ["ນິວ", "ຕຣອນ"]),       # ຣ before the vowel carrier ອ
    ("ໄຕຣປິດົກ", ["ໄຕຣ", "ປິ", "ດົກ"]),
    ("ຈັກກຣາດ", ["ຈັກ", "ກຣາດ"]),
    ("ຣາຊ", ["ຣາຊ"]),                   # lone ຣ onset unchanged
])
def test_syllables_r_clusters(word, expected):
    assert syllables(word) == expected


# After a lead vowel, ຣ that carries its own vowel sign starts the next syllable.
@pytest.mark.parametrize("word,expected", [
    ("ກະເສຣາ", ["ກະ", "ເສ", "ຣາ"]),
    ("ເສຣີພາບ", ["ເສ", "ຣີ", "ພາບ"]),
    ("ໂທຣະເລກ", ["ໂທ", "ຣະ", "ເລກ"]),
    ("ກາໂບຣອນ", ["ກາ", "ໂບ", "ຣອນ"]),     # ຣ + vowel carrier ອ
    ("ໄຮໂດຣເຈນ", ["ໄຮ", "ໂດຣ", "ເຈນ"]),    # no vowel sign after ຣ: a cluster
    ("ແບຣນ", ["ແບຣນ"]),
])
def test_syllables_lead_vowel_before_ro(word, expected):
    assert syllables(word) == expected
