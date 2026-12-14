"""Word frequencies from a Lao Wikipedia dump.

``wiki_plaintext`` streams article text out of a ``pages-articles`` dump with
simple wiki-markup stripping, ``count_ngrams`` counts syllable n-grams inside
runs of Lao letters, and ``word_counts`` looks up each wordlist entry's
syllable sequence in those counts.
"""

from __future__ import annotations

import bz2
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

from kaoke_dict.lao_text import CONSONANTS, LEAD, is_lao_word, normalize, syllables

# --- wiki markup -------------------------------------------------------------

_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_REF_RE = re.compile(r"<ref[^>]*/>|<ref[^>]*>.*?</ref\s*>", re.S | re.I)
_TEMPLATE_RE = re.compile(r"\{\{[^{}]*\}\}")              # innermost {{…}}
_TABLE_RE = re.compile(r"\{\|(?:(?!\{\|).)*?\|\}", re.S)  # innermost {|…|}
_LINK_RE = re.compile(r"\[\[([^\[\]]*)\]\]")              # innermost [[…]]
_EXT_LINK_RE = re.compile(r"\[(?:https?:)?//[^\s\]]*\s*([^\]]*)\]")
_TAG_RE = re.compile(r"<[^>]*>")
_QUOTES_RE = re.compile(r"'{2,}")
# [[Category:…]] links name the category, not article text: drop them.
_CATEGORY_PREFIXES = ("category", "ໝວດ", "ຫມວດ")


def _strip_innermost(pattern: re.Pattern[str], text: str) -> str:
    """Remove matches of ``pattern`` until none are left (handles nesting)."""
    while True:
        text, n = pattern.subn("", text)
        if not n:
            return text


def _link_text(match: re.Match[str]) -> str:
    """``[[a|b]]`` -> ``b``, ``[[a]]`` -> ``a``, category links -> ``''``."""
    inner = match.group(1)
    target = inner.split("|", 1)[0].strip().lower()
    if ":" in target and target.startswith(_CATEGORY_PREFIXES):
        return ""
    return inner.rsplit("|", 1)[-1]


def strip_markup(wikitext: str) -> str:
    """Return ``wikitext`` with templates, refs, tables, comments and tags removed."""
    text = _COMMENT_RE.sub("", wikitext)
    text = _REF_RE.sub("", text)
    text = _strip_innermost(_TEMPLATE_RE, text)
    text = _strip_innermost(_TABLE_RE, text)
    while True:
        text, n = _LINK_RE.subn(_link_text, text)
        if not n:
            break
    text = _EXT_LINK_RE.sub(r"\1", text)
    text = _TAG_RE.sub("", text)
    return _QUOTES_RE.sub("", text)


# --- dump reader -------------------------------------------------------------


def _local(tag: str) -> str:
    """Tag name without its ``{namespace}`` prefix."""
    return tag.rsplit("}", 1)[-1]


def wiki_plaintext(xml_bz2: Path) -> Iterator[str]:
    """Yield the plain text of each article (namespace 0, not a redirect).

    The dump is streamed with ``iterparse``; each finished page is cleared
    from the tree so memory stays flat however large the dump is.
    """
    with bz2.open(xml_bz2, "rb") as f:
        events = ET.iterparse(f, events=("start", "end"))
        _, root = next(events)
        ns, text, redirect = None, None, False
        for event, elem in events:
            if event != "end":
                continue
            tag = _local(elem.tag)
            if tag == "ns":
                ns = (elem.text or "").strip()
            elif tag == "redirect":
                redirect = True
            elif tag == "text":
                text = elem.text or ""
            elif tag == "page":
                if ns == "0" and not redirect and text:
                    plain = strip_markup(text).strip()
                    if plain:
                        yield plain
                ns, text, redirect = None, None, False
                root.clear()


# --- counting ----------------------------------------------------------------


def count_ngrams(runs: Iterable[list[str]], max_n: int = 4) -> Counter[tuple[str, ...]]:
    """Count syllable n-grams (1..``max_n``) that lie inside a single run."""
    counts: Counter[tuple[str, ...]] = Counter()
    for run in runs:
        run = [sys.intern(s) for s in run]  # many repeats: share the strings
        for n in range(1, min(max_n, len(run)) + 1):
            counts.update(tuple(run[i:i + n]) for i in range(len(run) - n + 1))
    return counts


def count_targets(
    runs: Iterable[list[str]], targets: set[tuple[str, ...]]
) -> Counter[tuple[str, ...]]:
    """Count only the syllable sequences in ``targets`` (any length).

    For long wordlist words: counting every n-gram up to their length would
    hold millions of sequences nobody asks for.
    """
    counts: Counter[tuple[str, ...]] = Counter()
    lengths = sorted({len(t) for t in targets})
    for run in runs:
        for n in lengths:
            for i in range(len(run) - n + 1):
                gram = tuple(run[i:i + n])
                if gram in targets:
                    counts[gram] += 1
    return counts


def _is_syllable_word(syl: str) -> bool:
    """A lone syllable is a word candidate only if it starts like a syllable."""
    return (
        is_lao_word(syl)
        and (syl[0] in CONSONANTS or syl[0] in LEAD)
        and any(ch in CONSONANTS for ch in syl)
    )


def word_counts(
    words: Iterable[str], ngrams: Counter, min_single: int = 3
) -> dict[str, int]:
    """Frequency of each wordlist word, plus every common single syllable.

    Each entry is normalized first and keyed by its normalized form; entries
    that are not Lao words are skipped. A word's count is the count of its
    syllable tuple in ``ngrams`` (0 if never seen). Every syllable seen at
    least ``min_single`` times is added as a word too.
    """
    out: dict[str, int] = {}
    for raw in words:
        word = normalize(raw.strip())
        if not is_lao_word(word):
            continue
        out[word] = ngrams.get(tuple(syllables(word)), 0)
    for gram, n in ngrams.items():
        if len(gram) == 1 and n >= min_single and _is_syllable_word(gram[0]):
            out.setdefault(gram[0], n)
    return out
