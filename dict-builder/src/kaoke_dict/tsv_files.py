"""Loaders for the hand-edited TSV files (golden set, chat boost, overrides)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from kaoke_dict.lao_text import is_lao_word, normalize

GOLDEN_HEADER = ["input", "expected", "source", "note"]
BOOST_HEADER = ["word", "weight"]
OVERRIDES_HEADER = ["word", "code"]
GOLDEN_SOURCES = {"seed", "helper"}

_INPUT_RE = re.compile(r"^[a-z']+$")
_DICT_CODE_RE = re.compile(r"[a-z]+( [a-z]+)*")


class TsvError(ValueError):
    """Invalid TSV content; the message starts with ``path:line``."""


@dataclass(frozen=True)
class GoldenRow:
    input: str
    expected: str
    source: str
    note: str


def _is_lao(text: str) -> bool:
    """A dictionary word: Lao syllable letters only (no ໆ, ຯ or Lao digits)."""
    return is_lao_word(text)


def _is_lao_text(text: str) -> bool:
    """Anything in the Lao block: golden rows may record e.g. ຫຼາຍໆ as a target."""
    return bool(text) and all("\u0e80" <= ch <= "\u0eff" for ch in text)


def _read_text(path: Path) -> str:
    """Decode a TSV file: UTF-8 (with or without BOM) or UTF-16 with a BOM."""
    raw = path.read_bytes()
    try:
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return raw.decode("utf-16")  # consumes the BOM, picks the byte order
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise TsvError(
            f"{path}: cannot decode the file as UTF-8 or UTF-16. Save it from Google "
            "Sheets with File > Download > Tab-separated values (.tsv)"
        ) from None


def _rows(path: Path, header: list[str], min_cols: int):
    """Yield (line_no, columns) for data rows, after validating the header."""
    header_seen = False
    for line_no, raw in enumerate(_read_text(path).splitlines(), start=1):
        line = raw.rstrip("\r\n")
        if not line.strip() or line.startswith("#"):
            continue
        cols = [c.strip() for c in line.split("\t")]
        if not header_seen:
            if cols[: len(header)] != header:
                raise TsvError(
                    f"{path.name}:{line_no}: expected header {'<TAB>'.join(header)}"
                )
            header_seen = True
            continue
        if len(cols) < min_cols:
            raise TsvError(
                f"{path.name}:{line_no}: expected at least {min_cols} columns, got {len(cols)}"
            )
        yield line_no, cols
    if not header_seen:
        raise TsvError(f"{path.name}: empty file, expected header {'<TAB>'.join(header)}")


def load_golden(path: Path) -> list[GoldenRow]:
    rows = []
    for line_no, cols in _rows(path, GOLDEN_HEADER, 3):
        cols = cols + [""] * (4 - len(cols))
        inp, expected, source, note = cols[:4]
        expected = normalize(expected)
        where = f"{path.name}:{line_no}"
        if not _INPUT_RE.match(inp):
            raise TsvError(f"{where}: input must match [a-z']+, got {inp!r}")
        if not _is_lao_text(expected):
            raise TsvError(f"{where}: expected must be Lao script only, got {expected!r}")
        if source not in GOLDEN_SOURCES:
            raise TsvError(f"{where}: source must be one of {sorted(GOLDEN_SOURCES)}, got {source!r}")
        rows.append(GoldenRow(inp, expected, source, note))
    return rows


def load_boost(path: Path) -> dict[str, int]:
    boost: dict[str, int] = {}
    for line_no, cols in _rows(path, BOOST_HEADER, 2):
        word, weight = normalize(cols[0]), cols[1]
        where = f"{path.name}:{line_no}"
        if not _is_lao(word):
            raise TsvError(
                f"{where}: word must be Lao letters only (no ໆ, ຯ or Lao digits), got {word!r}"
            )
        try:
            boost[word] = int(weight)
        except ValueError:
            raise TsvError(f"{where}: weight must be an integer, got {weight!r}") from None
    return boost


def load_overrides(path: Path) -> list[tuple[str, str]]:
    pairs = []
    for line_no, cols in _rows(path, OVERRIDES_HEADER, 2):
        word, code = normalize(cols[0]), cols[1]
        where = f"{path.name}:{line_no}"
        if not _is_lao(word):
            raise TsvError(
                f"{where}: word must be Lao letters only (no ໆ, ຯ or Lao digits), got {word!r}"
            )
        if not _DICT_CODE_RE.fullmatch(code):
            raise TsvError(
                f"{where}: code must be a-z syllables separated by single spaces, got {code!r}"
            )
        pairs.append((word, code))
    return pairs
