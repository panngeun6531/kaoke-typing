"""Refuse a release without a filled-in manual-test sign-off (O1).

    python tools/check_signoff.py --version 1.2.3 [--root .]

The release job (.github/workflows/build-installer.yml) runs this for the
tagged version before it signs or publishes anything. It needs the committed
file ``docs/release/signoff/v<version>.md``, a copy of
``docs/release/signoff/TEMPLATE.md`` filled in by whoever ran
``docs/testing/manual-install-test.md``:

- ``Version: v<version>``, ``Tested build:``, ``Tester:``, ``Date:``
  (YYYY-MM-DD) and ``Approver:`` filled in;
- the OS builds table: at least one Windows 10 (build 1xxxx) and one
  Windows 11 (build 22000 or later) row, as docs/release/update-signing.md
  requires;
- the sections table: one row for every numbered section (``## N.``) of
  manual-install-test.md, each ``pass`` or ``n/a`` (``n/a`` needs a note);
  any ``fail`` refuses the release;
- no ``<...>`` placeholder left outside HTML comments.

Exit code 0 if the sign-off is complete, 1 (with every problem listed) if not.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIGNOFF_DIR = Path("docs/release/signoff")
MANUAL_TEST = Path("docs/testing/manual-install-test.md")
FIELDS = ("Version", "Tested build", "Tester", "Date", "Approver")
RESULTS = {"pass", "n/a"}
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_PLACEHOLDER = re.compile(r"<[^<>\n]*>")
_BUILD = re.compile(r"\b(\d{5})(?:\.\d+)?\b")


def signoff_path(root: Path, version: str) -> Path:
    return root / SIGNOFF_DIR / f"v{version}.md"


def manual_test_sections(text: str) -> list[str]:
    """The numbered sections (``## 7. ...`` -> ``7``) of manual-install-test.md."""
    return re.findall(r"^## (\d+)\.\s", text, re.M)


def _table(text: str, heading: str) -> list[list[str]]:
    """Rows (cells stripped) of the first Markdown table under ``## heading``."""
    m = re.search(r"^## " + re.escape(heading) + r"[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    rows = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue  # the |---| line
        rows.append(cells)
    return rows[1:]  # without the header row


def check_signoff(text: str, version: str, sections: list[str]) -> list[str]:
    """Return the problems with sign-off ``text`` for ``version`` (empty: complete)."""
    problems: list[str] = []
    body = _COMMENT.sub("", text)

    fields = {}
    for name in FIELDS:
        m = re.search(r"^" + re.escape(name) + r":[ \t]*(.*)$", body, re.M)
        value = m.group(1).strip() if m else ""
        fields[name] = value
        if not value:
            problems.append(f"'{name}:' is missing or empty")
    if fields["Version"] and fields["Version"] != f"v{version}":
        problems.append(f"'Version:' is {fields['Version']!r}, expected 'v{version}'")
    if fields["Date"]:
        try:
            date.fromisoformat(fields["Date"])
        except ValueError:
            problems.append(f"'Date:' must be YYYY-MM-DD, got {fields['Date']!r}")

    builds = []
    for row in _table(body, "OS builds"):
        found = [int(b) for b in _BUILD.findall(" ".join(row))]
        if found:
            builds.append(found[0])
    if not any(10240 <= b < 22000 for b in builds):
        problems.append("the 'OS builds' table has no Windows 10 row (build 1xxxx)")
    if not any(b >= 22000 for b in builds):
        problems.append("the 'OS builds' table has no Windows 11 row (build 22000 or later)")

    results: dict[str, tuple[str, str]] = {}
    for row in _table(body, "Sections"):
        if len(row) < 2:
            continue
        num = re.match(r"(\d+)\b", row[0])
        if num:
            results[num.group(1)] = (row[1].strip().lower(), row[2].strip() if len(row) > 2 else "")
    for s in sections:
        if s not in results:
            problems.append(f"section {s} of {MANUAL_TEST.as_posix()} has no row in 'Sections'")
            continue
        result, note = results[s]
        if result not in RESULTS:
            problems.append(f"section {s}: result is {result!r}, must be 'pass' or 'n/a'")
        elif result == "n/a" and not note:
            problems.append(f"section {s}: 'n/a' needs a note saying why")
    extra = sorted(set(results) - set(sections), key=int)
    if extra:
        problems.append(f"'Sections' lists sections that {MANUAL_TEST.as_posix()} does not have: "
                        + ", ".join(extra))

    left = sorted(set(_PLACEHOLDER.findall(body)))
    if left:
        problems.append("placeholders left: " + ", ".join(left))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True, help="a.b.c (the tag without 'v')")
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root")
    args = ap.parse_args(argv)
    if not _VERSION.match(args.version):
        print(f"error: version must be a.b.c, got {args.version!r}", file=sys.stderr)
        return 1
    path = signoff_path(args.root, args.version)
    rel = path.relative_to(args.root).as_posix()
    if not path.is_file():
        print(f"error: no manual-test sign-off {rel}; copy {SIGNOFF_DIR.as_posix()}/TEMPLATE.md, "
              f"fill it in after running {MANUAL_TEST.as_posix()} and commit it before tagging "
              f"v{args.version} (docs/release/update-signing.md)", file=sys.stderr)
        return 1
    sections = manual_test_sections((args.root / MANUAL_TEST).read_text(encoding="utf-8"))
    if not sections:
        print(f"error: no numbered sections found in {MANUAL_TEST.as_posix()}", file=sys.stderr)
        return 1
    problems = check_signoff(path.read_text(encoding="utf-8"), args.version, sections)
    if problems:
        print(f"error: {rel} is not a complete sign-off:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"{rel}: sign-off complete ({len(sections)} sections)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
