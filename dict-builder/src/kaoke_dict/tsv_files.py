"""Loaders for the hand-edited TSV files (golden set, chat boost, overrides)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

GOLDEN_HEADER = ["input", "expected", "source", "note"]
BOOST_HEADER = ["word", "weight"]
OVERRIDES_HEADER = ["word", "code"]
GOLDEN_SOURCES = {"seed", "helper"}

_INPUT_RE = re.compile(r"^[a-z']+$")
_DICT_CODE_RE = re.compile(r"^[a-z]+( [a-z]+)*$")


class TsvError(ValueError):
    """Invalid TSV content; the message starts with ``path:line``."""


@dataclass(frozen=True)
class GoldenRow:
    input: str
    expected: str
    source: str
    note: str


def _is_lao(text: str) -> bool:
    return bool(text) and all("\u0e80" <= ch <= "\u0eff" for ch in text)


def _rows(path: Path, header: list[str], min_cols: int):
    """Yield (line_no, columns) for data rows, after validating the header."""
    header_seen = False
    with open(path, encoding="utf-8", newline="") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.rstrip("\r\n")
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.split("\t")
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


def load_golden(path: Path) -> list[GoldenRow]:
    rows = []
    for line_no, cols in _rows(path, GOLDEN_HEADER, 3):
        cols = cols + [""] * (4 - len(cols))
        inp, expected, source, note = cols[:4]
        where = f"{path.name}:{line_no}"
        if not _INPUT_RE.match(inp):
            raise TsvError(f"{where}: input must match [a-z']+, got {inp!r}")
        if not _is_lao(expected):
            raise TsvError(f"{where}: expected must be Lao script only, got {expected!r}")
        if source not in GOLDEN_SOURCES:
            raise TsvError(f"{where}: source must be one of {sorted(GOLDEN_SOURCES)}, got {source!r}")
        rows.append(GoldenRow(inp, expected, source, note))
    return rows


def load_boost(path: Path) -> dict[str, int]:
    boost: dict[str, int] = {}
    for line_no, cols in _rows(path, BOOST_HEADER, 2):
        word, weight = cols[0], cols[1]
        where = f"{path.name}:{line_no}"
        if not _is_lao(word):
            raise TsvError(f"{where}: word must be Lao script only, got {word!r}")
        try:
            boost[word] = int(weight)
        except ValueError:
            raise TsvError(f"{where}: weight must be an integer, got {weight!r}") from None
    return boost


def load_overrides(path: Path) -> list[tuple[str, str]]:
    pairs = []
    for line_no, cols in _rows(path, OVERRIDES_HEADER, 2):
        word, code = cols[0], cols[1]
        where = f"{path.name}:{line_no}"
        if not _is_lao(word):
            raise TsvError(f"{where}: word must be Lao script only, got {word!r}")
        if not _DICT_CODE_RE.match(code):
            raise TsvError(
                f"{where}: code must be a-z syllables separated by single spaces, got {code!r}"
            )
        pairs.append((word, code))
    return pairs
