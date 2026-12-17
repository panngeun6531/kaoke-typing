"""Write the GitHub release notes for one Kaoke Typing release.

    python tools/make_release_notes.py --version 1.2.3 --commit <sha> \\
        --fork-commit <sha> [--librime-tag 1.13.1] --out release-notes.md

The release job (.github/workflows/build-installer.yml) passes them to
``gh release create --notes-file``. L3 (GPL-3 corresponding source): the
installer contains binaries built from this repository *and* from the Weasel
fork (kaoke-weasel, the ``weasel/`` submodule). The notes name both commits
and link both source trees at those commits, the licences, and the
third-party notices. GitHub's own "Source code" archives of a release do not
contain the submodule, so the notes also say how to get the full source.

Commits must be full 40-character hex SHA-1s (``git rev-parse HEAD``), so the
links never move.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_URL = "https://github.com/panngeun6531/kaoke-typing"
FORK_URL = "https://github.com/panngeun6531/kaoke-weasel"
LIBRIME_URL = "https://github.com/rime/librime"
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_TAG = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]*$")


def check_sha(name: str, sha: str) -> str:
    """Return ``sha`` stripped and lower-cased; ValueError unless 40 hex digits."""
    s = sha.strip().lower()
    if not _SHA.match(s):
        raise ValueError(f"{name} must be a full 40-character commit SHA, got {sha!r}")
    return s


def make_release_notes(version: str, commit: str, fork_commit: str,
                       librime_tag: str | None = None) -> str:
    """Return the Markdown release notes for ``version`` (``a.b.c``)."""
    if not _VERSION.match(version):
        raise ValueError(f"version must be a.b.c, got {version!r}")
    commit = check_sha("commit", commit)
    fork_commit = check_sha("fork commit", fork_commit)
    if librime_tag is not None and not _TAG.match(librime_tag):
        raise ValueError(f"bad librime tag {librime_tag!r}")
    installer = f"kaoke-typing-{version}-installer.exe"
    src = f"{REPO_URL}/tree/{commit}"
    fork = f"{FORK_URL}/tree/{fork_commit}"
    blob = f"{REPO_URL}/blob/{commit}"
    lines = [
        f"Kaoke Typing {version}: a romanized Lao input method for Windows.",
        "",
        "## Download",
        "",
        f"- `{installer}`: the installer (Windows 10 and 11). It is not "
        "Authenticode-signed yet, so Windows may show \"Windows protected your PC\": "
        "click **More info**, then **Run anyway**.",
        "- `SHA256SUMS`: the installer's SHA-256.",
        "- `appcast.xml`: the feed for the in-app update check (off by default). "
        "The installer is EdDSA-signed for it.",
        "",
        "Windows 11 on ARM64: the installer installs and uninstalls there (checked "
        "by CI), but typing on real ARM64 hardware is only tested if the sign-off "
        "below lists an ARM64 build.",
        "",
        f"Manual-test sign-off for this release (tested Windows builds): "
        f"[docs/release/signoff/v{version}.md]({blob}/docs/release/signoff/v{version}.md).",
        "",
        "## Source code (GPL-3.0)",
        "",
        "Kaoke Typing is free software under the GNU General Public License "
        "version 3. This release was built from:",
        "",
        f"- Kaoke Typing, commit [`{commit}`]({src}): {src}",
        f"- the Weasel fork kaoke-weasel (the `weasel/` submodule), commit "
        f"[`{fork_commit}`]({fork}): {fork}",
    ]
    if librime_tag:
        lines.append(f"- librime (rime.dll, BSD-3-Clause), release "
                     f"[`{librime_tag}`]({LIBRIME_URL}/tree/{librime_tag})")
    lines += [
        "",
        f"Licences: [LICENSE]({blob}/LICENSE) (GPL-3.0), the fork's "
        f"[LICENSE.txt]({FORK_URL}/blob/{fork_commit}/LICENSE.txt), and the "
        f"third-party notices in [installer/third_party]({src}/installer/third_party).",
        "",
        "GitHub's \"Source code\" archives below do not contain the submodule. "
        "The complete source:",
        "",
        "```",
        f"git clone {REPO_URL}.git",
        "cd kaoke-typing",
        f"git checkout {commit}",
        "git submodule update --init weasel",
        "```",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True, help="a.b.c (the tag without 'v')")
    ap.add_argument("--commit", required=True, help="kaoke-typing commit SHA (40 hex)")
    ap.add_argument("--fork-commit", required=True, help="weasel submodule commit SHA (40 hex)")
    ap.add_argument("--librime-tag", help="librime release the rime.dll files come from")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        notes = make_release_notes(args.version, args.commit, args.fork_commit,
                                   args.librime_tag)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    args.out.write_bytes(notes.encode("utf-8"))
    print(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
