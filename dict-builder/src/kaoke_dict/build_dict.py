"""Build schema/lao_karaoke.dict.yaml from the word list, counts and TSV overrides."""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .lao_text import normalize
from .romanize import UnsupportedLao, romanize_word, u_variant
from .tsv_files import load_boost, load_overrides

SOURCES = Path(__file__).resolve().parents[2] / "sources"
REPORT_MIN_COUNT = 50  # skipped words this frequent are listed on stderr
# The u spelling of a ັ word (ຮັກ -> huk) gets weight // 4 (at least 1), so real
# u-vowel words with the same code (ຮູບ hup vs ຮັບ) keep first place.
U_VARIANT_DIVISOR = 4


@dataclass(frozen=True)
class DictEntry:
    text: str
    code: str
    weight: int


def build_entries(
    counts: dict[str, int],
    boost: dict[str, int],
    overrides: list[tuple[str, str]],
) -> tuple[list[DictEntry], list[str]]:
    extra: dict[str, list[str]] = {}
    for word, code in overrides:
        extra.setdefault(word, []).append(code)

    words = set(counts) | set(boost) | set(extra)
    entries: set[DictEntry] = set()
    skipped: list[str] = []
    for word in words:
        weight = max(counts.get(word, 0), boost.get(word, 0))
        codes: list[str] = []
        variant: str | None = None
        try:
            codes.append(romanize_word(word))
            variant = u_variant(word)
        except UnsupportedLao:
            if word not in extra:
                skipped.append(word)
                continue
        codes.extend(extra.get(word, []))
        for code in codes:
            entries.add(DictEntry(word, code, weight))
        if variant is not None and variant not in codes:
            entries.add(DictEntry(word, variant, max(1, weight // U_VARIANT_DIVISOR)))

    ordered = sorted(entries, key=lambda e: (-e.weight, e.text, e.code))
    skipped.sort(key=lambda w: (-max(counts.get(w, 0), boost.get(w, 0)), w))
    return ordered, skipped


def render_dict(entries: list[DictEntry], version: str) -> str:
    header = (
        "# Rime dictionary\n"
        "---\n"
        "name: lao_karaoke\n"
        f'version: "{version}"\n'
        "sort: by_weight\n"
        "use_preset_vocabulary: false\n"
        "...\n\n"
    )
    return header + "".join(f"{e.text}\t{e.code}\t{e.weight}\n" for e in entries)


def load_counts(word_counts: Path, wordlist: Path) -> dict[str, int]:
    """Read corpus counts, flooring weights at 1 and neutralising non-wordlist noise."""
    words = {
        normalize(line.strip())
        for line in wordlist.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    counts: dict[str, int] = {}
    with word_counts.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        header = next(reader, None)
        if header != ["word", "count"]:
            raise ValueError(f"{word_counts.name}:1: expected header word<TAB>count")
        for row in reader:
            if len(row) < 2 or not row[0]:
                continue
            try:
                n = int(row[1])
            except ValueError:
                raise ValueError(
                    f"{word_counts.name}:{reader.line_num}: count must be an integer, "
                    f"got {row[1]!r}") from None
            word = normalize(row[0])
            if word in words:
                counts[word] = max(counts.get(word, 0), n, 1)
            else:
                counts.setdefault(word, 1)
    for word in words:
        counts.setdefault(word, 1)
    return counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("schema/lao_karaoke.dict.yaml"))
    ap.add_argument("--version", default=date.today().strftime("%Y.%m.%d"))
    ap.add_argument("--sources", type=Path, default=SOURCES)
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    counts = load_counts(args.sources / "word_counts.tsv", args.sources / "wordlist.txt")
    boost = {normalize(w): n for w, n in load_boost(args.sources / "chat_boost.tsv").items()}
    overrides = [(normalize(w), c) for w, c in load_overrides(args.sources / "overrides.tsv")]
    for w in list(boost) + [w for w, _ in overrides]:
        counts.setdefault(w, 1)

    entries, skipped = build_entries(counts, boost, overrides)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="\n") as f:
        f.write(render_dict(entries, args.version))
    print(f"entries: {len(entries)}")
    for word in skipped:  # most frequent first
        count = counts.get(word, 0)
        if count >= REPORT_MIN_COUNT:
            print(f"skipped (count>={REPORT_MIN_COUNT}): {word}\t{count}", file=sys.stderr)
    print(f"skipped: {len(skipped)} words", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
