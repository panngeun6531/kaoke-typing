"""Word frequencies from a Lao Wikipedia dump.

``wiki_plaintext`` streams article text out of a ``pages-articles`` dump with
simple wiki-markup stripping, and ``count_words`` segments runs of Lao
syllables by longest match against a wordlist and counts the words found.
"""

from __future__ import annotations

import bz2
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

from kaoke_dict.lao_text import CONSONANTS, LEAD, is_lao_word, normalize, syllables

# --- wiki markup -------------------------------------------------------------

_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_REF_RE = re.compile(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref\s*>", re.S | re.I)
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


def _lexicon(words: Iterable[str]) -> dict[tuple[str, ...], str]:
    """Map each valid wordlist word's syllable tuple to its normalized form."""
    lexicon: dict[tuple[str, ...], str] = {}
    for raw in words:
        word = normalize(raw.strip())
        if is_lao_word(word):
            lexicon[tuple(syllables(word))] = word
    return lexicon


def _is_syllable_word(syl: str) -> bool:
    """A lone syllable is a word candidate only if it starts like a syllable."""
    return (
        is_lao_word(syl)
        and (syl[0] in CONSONANTS or syl[0] in LEAD)
        and any(ch in CONSONANTS for ch in syl)
    )


def count_words(
    runs: Iterable[list[str]],
    words: Iterable[str],
    max_len: int = 4,
    min_single: int = 3,
) -> dict[str, int]:
    """Count wordlist words in ``runs`` by greedy longest-match segmentation.

    Wordlist entries are normalized and keyed by their syllables; entries
    that are not Lao words are skipped. Each run is scanned left to right:
    the longest entry of at most ``max_len`` syllables that starts at the
    current syllable is counted and skipped over; if none matches, that one
    syllable is counted as a token of its own. Matches never cross runs.

    The result holds every valid wordlist word (0 if never matched), plus
    every non-wordlist syllable token seen at least ``min_single`` times.
    """
    lexicon = _lexicon(words)
    counts = dict.fromkeys(lexicon.values(), 0)
    tokens: Counter[str] = Counter()
    for run in runs:
        i = 0
        while i < len(run):
            for n in range(min(max_len, len(run) - i), 0, -1):
                word = lexicon.get(tuple(run[i:i + n]))
                if word is not None:
                    counts[word] += 1
                    i += n
                    break
            else:
                tokens[run[i]] += 1
                i += 1
    for syl, n in tokens.items():
        if n >= min_single and _is_syllable_word(syl):
            counts[syl] = counts.get(syl, 0) + n
    return counts
