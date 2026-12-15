"""Lao text normalization and syllable segmentation.

``normalize`` folds legacy spellings into the modern Unicode forms the
dictionary uses; ``segment`` splits running text into runs of Lao letters
and each run into orthographic syllables with a left-to-right scanner.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --- character classes -------------------------------------------------------

CONSONANTS = frozenset(
    [chr(c) for c in range(0x0E81, 0x0EAF)
     if c not in (0x0E83, 0x0E85, 0x0E8B, 0x0EA4, 0x0EA6)]
    + ["\u0edc", "\u0edd", "\u0ede", "\u0edf"]  # ໜ ໝ and the Khmu letters
)
LEAD = frozenset("\u0ec0\u0ec1\u0ec2\u0ec3\u0ec4")  # ເ ແ ໂ ໃ ໄ
# ັ ິ ີ ຶ ື ຸ ູ ົ ໍ and the Pali virama ຺
ABOVE_BELOW = frozenset("\u0eb1\u0eb4\u0eb5\u0eb6\u0eb7\u0eb8\u0eb9\u0ebb\u0ecd\u0eba")
# ່ ້ ໊ ໋ ໌ and yamakkan ໎
TONE = frozenset("\u0ec8\u0ec9\u0eca\u0ecb\u0ecc\u0ece")
POST = frozenset("\u0eb0\u0eb2\u0eb3\u0ebd")  # ະ າ ຳ ຽ
LO_SUBSCRIPT = "\u0ebc"  # ຼ
FINALS = frozenset("ກງດນບມຍວ")
H_CLUSTER = frozenset("ງຍນມລວຣ")  # consonants that ຫ can lead
R_CLUSTER = frozenset("ກຂຄຕທປພຟຝບດສ")  # consonants that can lead ຣ (ພຣະ, ໂປຣ)
RO = "ຣ"

SYLLABLE_CHARS = CONSONANTS | LEAD | ABOVE_BELOW | TONE | POST | {LO_SUBSCRIPT}
_MARKS = ABOVE_BELOW | TONE | POST | {LO_SUBSCRIPT}  # cannot start a syllable
_RUN_RE = re.compile("[" + "".join(sorted(SYLLABLE_CHARS)) + "]+")

_SA, _AA, _AM, _NIKHAHIT = "\u0eb0", "\u0eb2", "\u0eb3", "\u0ecd"
_MAI_KAN, _MAI_KON, _NYO_SIGN = "\u0eb1", "\u0ebb", "\u0ebd"
_O, _WO, _NYO, _HO = "ອ", "ວ", "ຍ", "ຫ"
_AI_MAI_MUAN, _AI_MAI_MALAI, _KARAN = "\u0ec3", "\u0ec4", "\u0ecc"
_MAX_LOOKAHEAD = 50  # nesting limit of the ວ look-ahead in _core
_SHORT_VOWELS = frozenset("\u0eb4\u0eb6\u0eb8")  # ິ ຶ ຸ
# common words ending in ກ that are often followed by ວ່າ (ຫາກ|ວ່າ)
_K_FINAL_WORDS = frozenset(
    ["ຫ\u0eb2ກ", "ຈ\u0eb2ກ", "ຢ\u0eb2ກ", "ຍ\u0eb2ກ", "\u0ec2ລກ", "ລ\u0eb9ກ"]
)

# --- normalization -----------------------------------------------------------

_ZERO_WIDTH_RE = re.compile("[\u200b\u200c\u200d\ufeff]")
_WORD_BREAK_RE = re.compile("[\u200b\u200c]")  # ZWSP / ZWNJ: word breaks
_TONE_CLS = "".join(sorted(TONE))
_AB_CLS = "".join(sorted(ABOVE_BELOW))
_LO_LAST_RE = re.compile(f"([{_AB_CLS}{_TONE_CLS}]+){LO_SUBSCRIPT}")
_TONE_FIRST_RE = re.compile(f"([{_TONE_CLS}]+)([{_AB_CLS}]+)")
_NIKHAHIT_AA_RE = re.compile(f"{_NIKHAHIT}([{_TONE_CLS}]?){_AA}")
_AM_TONE_RE = re.compile(f"{_AM}([{_TONE_CLS}])")
_LEGACY = (
    ("\u0ec0\u0ec0", "\u0ec1"),  # ເເ typed for ແ
    ("ຫນ", "\u0edc"),             # ໜ
    ("ຫມ", "\u0edd"),             # ໝ
    ("ຫລ", "ຫ" + LO_SUBSCRIPT),   # ຫຼ
)


def normalize(text: str) -> str:
    """Return ``text`` with legacy Lao spellings folded to modern forms.

    Removes zero-width characters, maps ຫນ/ຫມ/ຫລ to ໜ/ໝ/ຫຼ, puts ຼ before
    vowel signs and vowel signs before tone marks, and turns ໍ + (tone) + າ
    into (tone) + ຳ.
    """
    text = _ZERO_WIDTH_RE.sub("", text)
    for old, new in _LEGACY:
        text = text.replace(old, new)
    text = _LO_LAST_RE.sub(LO_SUBSCRIPT + r"\1", text)
    text = _TONE_FIRST_RE.sub(r"\2\1", text)
    text = _NIKHAHIT_AA_RE.sub(r"\1" + _AM, text)
    return _AM_TONE_RE.sub(r"\1" + _AM, text)


# --- syllable scanner --------------------------------------------------------


@dataclass(frozen=True)
class _Core:
    """A syllable up to, but not including, its final consonant."""

    end: int
    has_vowel: bool
    needs_final: bool  # ັ ົ ຽ or a bare ອ/ວ carrier: closed syllables only
    closed: bool       # cannot take a final consonant


def _at(text: str, i: int) -> str:
    return text[i] if i < len(text) else ""


def _vowel_after_medial_wo(text: str, i: int) -> bool:
    """True if ``text[i:]`` is (tone)? then aa/sa/mai kan: ວ before it is a medial."""
    while _at(text, i) in TONE:
        i += 1
    return _at(text, i) in (_AA, _SA, _MAI_KAN)


def _is_medial_wo(text: str, k: int, lead: str, depth: int = 0) -> bool:
    """Whether the ວ just before ``k`` is the second consonant of the onset."""
    if not lead:
        return _vowel_after_medial_wo(text, k)  # ຄວາມ, ກວ່າ
    while _at(text, k) in TONE:
        k += 1
    x = _at(text, k)
    if lead in (_AI_MAI_MUAN, _AI_MAI_MALAI):
        return x not in _MARKS  # ໄກວ, but ໄປ|ວັດ
    if x not in FINALS or _at(text, k + 1) in _MARKS:
        return False  # ແມວ, ແມວ|ກິນ: ວ is the final
    rest = k + 1
    if rest == len(text):
        return True  # ແຂວງ
    if x == "ກ" and _at(text, rest) == _WO and _vowel_after_medial_wo(text, rest + 1):
        return False
    return _core(text, rest, depth + 1).has_vowel  # ແຂວງ|ວຽງ, but ແມວ|ນອນ


def _is_h_cluster(text: str, j: int, has_lead: bool) -> bool:
    """Whether ``text[j]`` after ຫ forms one onset with it."""
    if text[j] not in H_CLUSTER:
        return False
    if text[j] == _WO and not has_lead:
        nxt = _at(text, j + 1)
        # ຫວຍ, ຫວນ: ວ is the vowel carrier, not part of the onset
        return not (nxt in CONSONANTS and nxt != _O)
    return True


def _has_own_vowel(text: str, i: int) -> bool:
    """True if ``text[i:]`` is (tone)* then a vowel sign or the carrier ອ."""
    while _at(text, i) in TONE:
        i += 1
    return _at(text, i) in ABOVE_BELOW | POST | {_O}


def _core(text: str, i: int, depth: int = 0) -> _Core:
    """Scan lead vowel, onset, vowel signs and vowel carrier from ``i``.

    A consonant + ຣ onset (ພຣະ, ໂປຣ) is tried first and kept only if the
    syllable then has a vowel; otherwise ຣ starts the next syllable. After a
    lead vowel, a ຣ with its own vowel sign or ອ starts the next syllable
    too (ເສ|ຣີ|ພາບ, ໂທ|ຣະ|ເລກ, ກາ|ໂບ|ຣອນ, but ໂປຣ, ແກຣມ).

    ``depth`` counts the nested look-aheads of :func:`_is_medial_wo`; past
    ``_MAX_LOOKAHEAD`` the scan stops guessing and reads no vowel.
    """
    if depth > _MAX_LOOKAHEAD:
        return _Core(i, False, False, True)
    j = i
    lead = _at(text, j) if _at(text, j) in LEAD else ""
    j += bool(lead)
    if _at(text, j) not in CONSONANTS:
        if lead:  # a lone lead vowel
            return _Core(j, True, False, True)
        while j < len(text) and text[j] not in CONSONANTS | LEAD:
            j += 1  # stray marks: keep them together, never loop forever
        return _Core(j, False, False, True)

    initial = text[j]
    j += 1
    if initial in R_CLUSTER and _at(text, j) == RO and not (
            lead and _has_own_vowel(text, j + 1)):
        clustered = _core_after_onset(text, j + 1, lead, depth)
        if clustered.has_vowel:
            return clustered
    elif initial == _HO and j < len(text) and _is_h_cluster(text, j, bool(lead)):
        j += 1
    return _core_after_onset(text, j, lead, depth)


def _core_after_onset(text: str, j: int, lead: str, depth: int = 0) -> _Core:
    """Finish :func:`_core` from ``j``, just after the onset consonant(s)."""
    if _at(text, j) == LO_SUBSCRIPT:
        j += 1
    if _at(text, j) == _WO and _is_medial_wo(text, j + 1, lead, depth):
        j += 1

    vowels: list[str] = []
    while _at(text, j) in ABOVE_BELOW:
        vowels.append(text[j])
        j += 1
    while _at(text, j) in TONE:
        j += 1
    while _at(text, j) in POST:
        vowels.append(text[j])
        j += 1
        if vowels[-1] == _SA:
            return _Core(j, True, False, True)

    last = vowels[-1] if vowels else ""
    has_vowel = bool(lead or vowels)
    closed = (
        lead in (_AI_MAI_MUAN, _AI_MAI_MALAI)
        or _AM in vowels or _NIKHAHIT in vowels    # ຳ, ໍ (ບໍ່, ກໍ)
        or (lead == "\u0ec0" and _AA in vowels)    # ເ-ົາ
    )
    needs_final = last in (_MAI_KAN, _MAI_KON, _NYO_SIGN)

    carrier = _at(text, j)
    free = _at(text, j + 1) not in _MARKS  # carrier must not take vowel signs
    if carrier == _O and free and (not has_vowel or last in ("\u0eb6", "\u0eb7", _MAI_KAN)):
        # ຂອບ, ເມືອງ, ຄັອມ
        j += 1
        needs_final = not has_vowel or last == _MAI_KAN
        has_vowel = True
    elif carrier == _WO and free and (last == _MAI_KON or not has_vowel):
        # ຕົວ (open ua, no final) or ສ່ວນ (ua closed by a final)
        j += 1
        closed = last == _MAI_KON
        needs_final = not closed
        has_vowel = True
    elif carrier == _NYO and free and lead == "\u0ec0" and last in ("", "\u0eb5", "\u0eb7"):
        j += 1  # ເ-ຍ, ເ-ີຍ, ເ-ືຍ
        closed, needs_final = True, False
    return _Core(j, has_vowel, needs_final, closed)


def _prefers_kw_cluster(text: str, i: int, j: int) -> bool:
    """Whether ``text[j]`` (ກ, before ວ) should start a ກວ syllable.

    Only for ກວ + (tone)? + າ after a syllable ``text[i:j]`` with a long or
    open vowel that is not a common ກ-final word: ດີ|ກວ່າ, but ທຸກ|ວັນ,
    ຮູ້ສຶກ|ວ່າ, ຫາກ|ວ່າ.
    """
    k = j + 2
    while _at(text, k) in TONE:
        k += 1
    if _at(text, k) != _AA:
        return False
    if any(ch in _SHORT_VOWELS for ch in text[i:j]):
        return False
    return "".join(ch for ch in text[i:j + 1] if ch not in TONE) not in _K_FINAL_WORDS


def _takes_final(text: str, i: int, j: int, core: _Core) -> bool:
    """Decide whether consonant ``text[j]`` closes the syllable ``text[i:j]``."""
    nxt = _at(text, j + 1)
    if not nxt:
        return True
    if nxt in _MARKS:
        return False  # it carries a vowel/tone: next syllable's onset
    if core.needs_final:
        return True
    if text[j] == "ກ" and nxt == _WO and _prefers_kw_cluster(text, i, j):
        return False  # ດີ|ກວ່າ
    if not _core(text, j + 1).has_vowel and _core(text, j).has_vowel:
        return False  # ມາ|ບອກ: the rest cannot stand alone without this onset
    return True


def _syllable_end(text: str, i: int) -> int:
    core = _core(text, i)
    j = core.end
    x = _at(text, j)
    if core.has_vowel and not core.closed and x in CONSONANTS:
        if x in FINALS:
            if _takes_final(text, i, j, core):
                j += 1
        elif (x not in (_O, _HO) and _at(text, j + 1) not in _MARKS
                and not _core(text, j).has_vowel):
            j += 1  # loanword final (ເຟສ|ບຸກ) rather than a bare consonant
    while _at(text, j) in CONSONANTS and _at(text, j + 1) == _KARAN:
        j += 2  # silenced consonant(s): ໄຊທ໌
    return j


def _split(run: str) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(run):
        j = _syllable_end(run, i)
        out.append(run[i:j])
        i = j
    return out


# --- public API --------------------------------------------------------------


def is_lao_word(s: str) -> bool:
    """True if ``s`` is non-empty and made only of syllable-building Lao letters."""
    return bool(s) and all(ch in SYLLABLE_CHARS for ch in s)


def syllables(word: str) -> list[str]:
    """Split one Lao word into syllables; raise ``ValueError`` on other characters."""
    norm = normalize(word)
    if not is_lao_word(norm):
        raise ValueError(f"not a Lao word: {word!r}")
    return _split(norm)


def segment(text: str) -> list[list[str]]:
    """Normalize ``text`` and split it into runs of Lao letters, each as syllables.

    Anything outside the syllable-building set (spaces, Latin, ASCII and Lao
    digits, ໆ, ຯ, punctuation) ends a run. U+200B and U+200C also end a run:
    they are split on before ``normalize`` would strip them.
    """
    return [
        _split(run)
        for chunk in _WORD_BREAK_RE.split(text)
        for run in _RUN_RE.findall(normalize(chunk))
    ]
