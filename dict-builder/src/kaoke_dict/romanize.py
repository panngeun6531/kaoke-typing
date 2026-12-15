"""Chat-style primary codes for Lao words (ສະບາຍດີ -> ``sa bai di``).

Each syllable is parsed into lead vowel, onset, medial ວ, vowel body and
final consonant, then mapped through the spec's tables. Tone marks are not
written. Alternate spellings (ny/gn, p/b, ...) belong to the RIME speller,
so every word gets exactly one primary code. The one exception is
``u_variant``: short ັ typed as u (ຮັກ -> huk) depends on the written vowel,
which the speller cannot see, so the dictionary build adds it as a second,
lower-weight entry.
"""

from __future__ import annotations

from collections.abc import Iterator

from kaoke_dict.lao_text import (
    CONSONANTS,
    FINALS,
    H_CLUSTER,
    LEAD,
    LO_SUBSCRIPT,
    R_CLUSTER,
    RO,
    TONE,
    normalize,
    syllables,
)


class UnsupportedLao(ValueError):
    """The text cannot be given a primary code (unknown letter or shape)."""


# --- tables ------------------------------------------------------------------

INITIALS = {
    "ກ": "k", "ຂ": "kh", "ຄ": "kh", "ງ": "ng", "ຈ": "j", "ສ": "s", "ຊ": "s",
    "ຍ": "ny", "ດ": "d", "ຕ": "t", "ຖ": "th", "ທ": "th", "ນ": "n", "ໜ": "n",
    "ບ": "b", "ປ": "p", "ຜ": "ph", "ພ": "ph", "ຝ": "f", "ຟ": "f", "ມ": "m",
    "ໝ": "m", "ຢ": "y", "ລ": "l", "ຣ": "l", "ວ": "v", "ຫ": "h", "ຮ": "h",
    "ອ": "",
}
FINAL_CODES = {
    "ກ": "k", "ງ": "ng", "ດ": "t", "ນ": "n", "ບ": "p", "ມ": "m", "ຍ": "i", "ວ": "o",
}
if set(FINAL_CODES) != FINALS:  # not an assert: must survive ``python -O``
    raise RuntimeError("FINAL_CODES and lao_text.FINALS disagree")
MAX_SYLLABLES = 64  # no real word is longer; guards pathological input

# Final-consonant rule of a vowel shape.
_OPEN, _ANY, _CLOSED = "open", "any", "closed"  # no final / optional / required

# (lead, body after the onset, code, final rule); tone marks already removed.
_VOWELS: tuple[tuple[str, str, str, str], ...] = (
    ("", "ະ", "a", _OPEN),                    # ະ
    ("", "ັ", "a", _CLOSED),                  # ັ
    ("", "າ", "a", _ANY),                     # າ
    ("", "ິ", "i", _ANY),                     # ິ
    ("", "ີ", "i", _ANY),                     # ີ
    ("", "ຶ", "ue", _ANY),                    # ຶ
    ("", "ື", "ue", _ANY),                    # ື
    ("", "ຸ", "u", _ANY),                     # ຸ
    ("", "ູ", "u", _ANY),                     # ູ
    ("ເ", "ະ", "e", _OPEN),              # ເ-ະ
    ("ເ", "ັ", "e", _CLOSED),            # ເ-ັ (ເປັນ)
    ("ເ", "", "e", _ANY),                     # ເ-
    ("ແ", "ະ", "ae", _OPEN),             # ແ-ະ
    ("ແ", "ັ", "ae", _CLOSED),           # ແ-ັ
    ("ແ", "", "ae", _ANY),                    # ແ-
    ("ໂ", "ະ", "o", _OPEN),              # ໂ-ະ
    ("ໂ", "", "o", _ANY),                     # ໂ-
    ("", "ົ", "o", _CLOSED),                  # ົ (ກົດ)
    ("", "ອ", "o", _CLOSED),                       # -ອ- (ຂອບ)
    ("ເ", "າະ", "o", _OPEN),        # ເ-າະ
    ("", "ັອ", "o", _CLOSED),                 # -ັອ- (ຄັອມ)
    ("ເ", "ິ", "oe", _ANY),              # ເ-ິ
    ("ເ", "ີ", "oe", _ANY),              # ເ-ີ
    ("ເ", "ຍ", "ia", _OPEN),                  # ເ-ຍ
    ("", "ຽ", "ia", _CLOSED),                 # -ຽ- (ຮຽນ)
    ("ເ", "ືອ", "uea", _ANY),            # ເ-ືອ
    ("", "ົວ", "ua", _OPEN),                  # -ົວ (ຕົວ)
    ("", "ວ", "ua", _CLOSED),                      # -ວ- (ສ່ວນ)
    ("ໄ", "", "ai", _OPEN),                   # ໄ-
    ("ໃ", "", "ai", _OPEN),                   # ໃ-
    ("ເ", "ົາ", "ao", _OPEN),       # ເ-ົາ
    ("", "ຳ", "am", _OPEN),                   # ຳ
    ("", "ໍ", "o", _OPEN),                    # ໍ (ບໍ່)
)
# Longest body first, so ເ-ຍ beats ເ- + final ຍ and -ົວ beats ົ + final ວ.
_VOWELS_BY_LENGTH = tuple(sorted(_VOWELS, key=lambda v: -len(v[1])))

_KARAN = "໌"  # ໌ silences the consonant before it
_TONE_MARKS = TONE - {_KARAN, "໎"}  # ່ ້ ໊ ໋; yamakkan stays and fails
_HO, _WO = "ຫ", "ວ"


# --- syllable parser ---------------------------------------------------------


def _strip_marks(syl: str) -> str:
    """Drop tone marks and karan-silenced consonants (ຈັນທ໌ -> ຈັນ)."""
    out: list[str] = []
    for ch in syl:
        if ch in _TONE_MARKS:
            continue
        if ch == _KARAN:
            if not out or out[-1] not in CONSONANTS:
                raise UnsupportedLao(f"stray karan in {syl!r}")
            out.pop()
            continue
        out.append(ch)
    return "".join(out)


def _onsets(s: str, i: int) -> Iterator[tuple[str, int]]:
    """Yield (code, end) for each reading of the onset at ``s[i]``, best first."""
    c = s[i] if i < len(s) else ""
    if c == _HO and i + 1 < len(s):
        nxt = s[i + 1]
        if nxt == LO_SUBSCRIPT:
            yield "l", i + 2       # ຫຼ
            return
        if nxt in H_CLUSTER:
            yield INITIALS[nxt], i + 2  # ຫງ ຫຍ ຫວ ...; ຫວຍ falls back to ຫ
    if c in R_CLUSTER and s[i + 1:i + 2] == RO:
        yield INITIALS[c] + "r", i + 2  # ພຣະ -> phra, ໂປຣ -> pro
    if c in INITIALS:
        yield INITIALS[c], i + 1


_SHORT_A = ("", "ັ", "a", _CLOSED)  # plain ັ + final (ຮັກ); not ເ-ັ, ແ-ັ, ັອ, າ, ຳ


def _rime(lead: str, rest: str) -> tuple[tuple[str, str, str, str], str] | None:
    """(vowel entry, final code) for vowel + final in ``rest`` (after the onset), or None."""
    for vowel in _VOWELS_BY_LENGTH:
        v_lead, body, _code, rule = vowel
        if v_lead != lead or not rest.startswith(body):
            continue
        tail = rest[len(body):]
        if not tail and rule != _CLOSED:
            return vowel, ""
        if len(tail) == 1 and tail in FINAL_CODES and rule != _OPEN:
            return vowel, FINAL_CODES[tail]
    return None


def _parse_syllable(syl: str) -> tuple[str, str, tuple[str, str, str, str], str]:
    """Split one syllable into (onset code, medial code, vowel entry, final code)."""
    s = normalize(syl)
    if not s or (s[0] not in LEAD and s[0] not in CONSONANTS):
        raise UnsupportedLao(f"syllable must start with a lead vowel or consonant: {syl!r}")
    s = _strip_marks(s)
    if not s:
        raise UnsupportedLao(f"nothing to read in syllable {syl!r}")
    lead = s[0] if s[0] in LEAD else ""
    for onset, j in _onsets(s, len(lead)):
        medials = [("", j)]
        if s[j:j + 1] == _WO:
            medials.append(("u", j + 1))  # ຄວາມ, ແຂວງ: tried after ວ as a vowel
        for medial, k in medials:
            rime = _rime(lead, s[k:])
            if rime is not None:
                return onset, medial, rime[0], rime[1]
    raise UnsupportedLao(f"no primary code for syllable {syl!r}")


def romanize_syllable(syl: str) -> str:
    """Return the primary code of one Lao syllable, e.g. ``ຄວາມ`` -> ``khuam``."""
    onset, medial, vowel, final = _parse_syllable(syl)
    return onset + medial + vowel[2] + final


def _word_syllables(word: str) -> list[str]:
    try:
        parts = syllables(word)
    except ValueError as exc:
        raise UnsupportedLao(str(exc)) from exc
    except RecursionError:
        raise UnsupportedLao("word is too deeply nested to read") from None
    if len(parts) > MAX_SYLLABLES:
        raise UnsupportedLao(f"word has {len(parts)} syllables (max {MAX_SYLLABLES})")
    return parts


def romanize_word(word: str) -> str:
    """Return the primary code of a Lao word: syllable codes joined by spaces."""
    return " ".join(romanize_syllable(p) for p in _word_syllables(word))


def u_variant(word: str) -> str | None:
    """Code with ``u`` for the ``a`` of every short-ັ syllable (ຮັກ -> ``huk``).

    Chat often writes the short a of ັ as u. Only the plain ັ + final shape
    counts: ເ-ັ, ແ-ັ, ັອ, long າ and ຳ keep their code, and so does ັ after
    a medial ວ (ຄວັນ ``khuan``), where ``khuun`` would be noise. Returns None
    when no syllable changes. Raises UnsupportedLao like ``romanize_word``.
    """
    codes: list[str] = []
    changed = False
    for part in _word_syllables(word):
        onset, medial, vowel, final = _parse_syllable(part)
        if vowel == _SHORT_A and not medial:
            codes.append(onset + "u" + final)
            changed = True
        else:
            codes.append(onset + medial + vowel[2] + final)
    return " ".join(codes) if changed else None
