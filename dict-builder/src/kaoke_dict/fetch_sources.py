"""Download the Lao Wikipedia dump and write ``sources/word_counts.tsv``.

Usage::

    python -m kaoke_dict.fetch_sources [--refresh-wordlist] [--force-download]

The dump goes to ``build/`` (git-ignored). ``sources/wordlist.txt`` is read
as is; ``--refresh-wordlist`` rebuilds it from the licensed word lists in
``WORDLIST_SOURCES`` (see ``sources/LICENSES.md``), as does a missing file.
Words are counted by longest-match segmentation of the Wikipedia article
text against the wordlist (``corpus.count_words``).
"""

from __future__ import annotations

import argparse
import csv
import io
import shutil
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from kaoke_dict.corpus import count_words, wiki_plaintext
from kaoke_dict.lao_text import is_lao_word, normalize, segment, syllables

DICT_BUILDER = Path(__file__).resolve().parents[2]
SOURCES = DICT_BUILDER / "sources"
BUILD = DICT_BUILDER.parent / "build"
WORDLIST = SOURCES / "wordlist.txt"
WORD_COUNTS = SOURCES / "word_counts.tsv"

WIKI_URL = "https://dumps.wikimedia.org/lowiki/latest/lowiki-latest-pages-articles.xml.bz2"
USER_AGENT = "kaoke-dict/0.1 (Lao dictionary builder)"


# --- word list sources ---------------------------------------------------------


def parse_text_list(text: str) -> list[str]:
    """One word per line; skip blank lines and ``#`` comments."""
    words = (line.strip() for line in text.lstrip("﻿").splitlines())
    return [w for w in words if w and not w.startswith("#")]


def parse_csv_column(text: str, column: str) -> list[str]:
    """The stripped values of one named CSV column."""
    rows = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    if column not in (rows.fieldnames or []):
        raise ValueError(f"CSV has no column {column!r} (found {rows.fieldnames})")
    return [row[column].strip() for row in rows if row.get(column)]


@dataclass(frozen=True)
class WordSource:
    name: str
    url: str
    parse: Callable[[str], list[str]]


WORDLIST_SOURCES = (
    WordSource(  # BSD-2-Clause (Wilson & Campbell) + Unicode License
        "icu-laodict",
        "https://raw.githubusercontent.com/unicode-org/icu/main/"
        "icu4c/source/data/brkitr/dictionaries/laodict.txt",
        parse_text_list,
    ),
    WordSource(  # Apache-2.0
        "google-lo-spellcheck",
        "https://raw.githubusercontent.com/google/language-resources/master/"
        "lo/data_sets/lo_spellcheck_dict.txt",
        parse_text_list,
    ),
    WordSource(  # MIT (Lao MPT E-Government Center), headword column only
        "mopt-lao-eng-dictionary",
        "https://raw.githubusercontent.com/google/language-resources/master/"
        "third_party/lo_dictionary_by_mopt_laos/lao-eng-dictionary.csv",
        lambda text: parse_csv_column(text, "LaoWord"),
    ),
)


def merge_wordlists(lists: Iterable[Iterable[str]]) -> list[str]:
    """Normalize, keep only Lao words, dedupe and sort."""
    merged = {normalize(w.strip()) for words in lists for w in words}
    return sorted(w for w in merged if is_lao_word(w))


# --- download ------------------------------------------------------------------


def download(url: str, dest: Path, *, retries: int = 5, timeout: int = 60) -> Path:
    """Stream ``url`` to ``dest`` (via ``dest.part``), retrying with backoff."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp, open(part, "wb") as out:
                shutil.copyfileobj(resp, out, length=1 << 20)
            part.replace(dest)
            return dest
        except OSError as err:  # URLError, timeouts and resets are all OSErrors
            part.unlink(missing_ok=True)
            print(f"download {url} failed (attempt {attempt}/{retries}): {err}")
            if attempt == retries or (
                    isinstance(err, urllib.error.HTTPError) and 400 <= err.code < 500):
                raise
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def refresh_wordlist() -> list[str]:
    """Download every source in ``WORDLIST_SOURCES`` and rewrite ``wordlist.txt``."""
    lists = []
    for source in WORDLIST_SOURCES:
        path = download(source.url, BUILD / "wordlists" / Path(source.url).name)
        words = source.parse(path.read_text(encoding="utf-8-sig"))
        print(f"{source.name}: {len(words)} entries")
        lists.append(words)
    merged = merge_wordlists(lists)
    WORDLIST.write_text("".join(w + "\n" for w in merged), encoding="utf-8", newline="\n")
    print(f"wordlist.txt: {len(merged)} words")
    return merged


def longest_word(words: Iterable[str]) -> int:
    """Syllable count of the longest valid wordlist word (at least 1).

    Longest-match segmentation uses this as ``max_len`` so that long
    compounds (ສາທາລະນະລັດ, ມະຫາວິທະຍາໄລ) are counted as whole words.
    """
    lengths = (len(syllables(w)) for w in map(normalize, words) if is_lao_word(w))
    return max(lengths, default=1)


# --- output --------------------------------------------------------------------


def write_counts(path: Path, counts: dict[str, int]) -> None:
    """Write ``word<TAB>count`` rows, most frequent first, ties by word."""
    rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("word\tcount\n")
        f.writelines(f"{w}\t{n}\n" for w, n in rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh-wordlist", action="store_true",
                        help="re-download the licensed word lists and rebuild wordlist.txt")
    parser.add_argument("--force-download", action="store_true",
                        help="download the Wikipedia dump even if build/ has one")
    parser.add_argument("--min-single", type=int, default=3,
                        help="add every non-wordlist syllable seen at least this often")
    args = parser.parse_args(argv)

    dump = BUILD / Path(WIKI_URL).name
    if args.force_download or not dump.exists():
        print(f"downloading {WIKI_URL}")
        download(WIKI_URL, dump)
    if args.refresh_wordlist or not WORDLIST.exists():
        words = refresh_wordlist()
    else:
        words = parse_text_list(WORDLIST.read_text(encoding="utf-8"))

    runs = [run for text in wiki_plaintext(dump) for run in segment(text)]
    counts = count_words(runs, words, max_len=longest_word(words),
                         min_single=args.min_single)
    write_counts(WORD_COUNTS, counts)
    seen = sum(1 for n in counts.values() if n)
    print(f"corpus: {len(runs)} runs, {sum(map(len, runs))} syllables")
    print(f"word_counts.tsv: {len(counts)} words ({seen} seen in Wikipedia, "
          f"{len(counts) - seen} wordlist-only with count 0)")


if __name__ == "__main__":
    main()
