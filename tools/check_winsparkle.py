"""Check that the fork's WinSparkle verifies EdDSA update signatures.

WinSparkle before 0.9 only knows DSA and silently ignores an ``EdDSAPub``
resource, so an update would install unverified. This fails (exit 1) unless:

- ``include/winsparkle-version.h`` says 0.9 or newer;
- the bundled ``WinSparkle.dll`` / ``WinSparkle.lib`` files are exactly the
  ones from the pinned release zip (so the header cannot be newer than the
  binaries that ship);
- ``WeaselServer/WeaselServer.rc`` has an ``EdDSAPub EDDSA {"<key>"}`` line
  whose key is 32 bytes of base64, or the placeholder. With ``--release`` the
  placeholder fails too: a release needs the real public key.

    python tools/check_winsparkle.py [weasel] [--release]
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MIN_VERSION = (0, 9)
PLACEHOLDER = "KAOKE_EDDSA_PUBLIC_KEY_PLACEHOLDER"

# https://github.com/vslavik/winsparkle/releases/download/v0.9.4/WinSparkle-0.9.4.zip
# SHA-256 6037df37fc263bd1650a1c4949681a9d40ffe991d01f35892a406cb5d103c976
# (the digest GitHub publishes for the asset). SHA-256 of each file taken from it:
PINNED_SHA256 = {
    "output/WinSparkle.dll":  # x64/Release/WinSparkle.dll
        "9b43b1c16ee39fb9a91b5bd75138767898779510e0836be2919250607cdbe8ab",
    "output/Win32/WinSparkle.dll":  # Win32/Release/WinSparkle.dll
        "6837653b02e2c3acf83ae5c76867c370c9bd83d14782d1f1e8a8c093c6c0fdf7",
    "lib/WinSparkle.lib":  # Win32/Release/WinSparkle.lib
        "ee91bdcd5e40760b071f17fe04391c50cf57cb8c3f73e861fa18105ac63d0d0c",
    "lib64/WinSparkle.lib":  # x64/Release/WinSparkle.lib
        "55cedd7152df575d6c521661908b52a6d188c89d9967d69560d7106ddbf5715b",
}

_VERSION = re.compile(r"^\s*#\s*define\s+WIN_SPARKLE_VERSION_(MAJOR|MINOR|MICRO)\s+(\d+)",
                      re.MULTILINE)
_EDDSA = re.compile(r'^[ \t]*EdDSAPub[ \t]+EDDSA[ \t]*\{[ \t]*"([^"]*)"[ \t]*\}', re.MULTILINE)


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    return data.decode("utf-8", errors="replace").lstrip("﻿")


def check(root: Path, release: bool) -> list[str]:
    """Return the problems found (empty if the tree is fine)."""
    problems: list[str] = []

    header = root / "include" / "winsparkle-version.h"
    if not header.is_file():
        problems.append(f"{header.as_posix()} not found")
    else:
        parts = dict(_VERSION.findall(read_text(header)))
        if set(parts) != {"MAJOR", "MINOR", "MICRO"}:
            problems.append(f"{header.as_posix()}: WIN_SPARKLE_VERSION_* not found")
        else:
            version = tuple(int(parts[k]) for k in ("MAJOR", "MINOR", "MICRO"))
            shown = ".".join(map(str, version))
            if version[:2] < MIN_VERSION:
                problems.append(f"WinSparkle {shown} cannot verify EdDSA; need "
                                f"{'.'.join(map(str, MIN_VERSION))} or newer")
            else:
                print(f"WinSparkle {shown}")

    for rel, expected in PINNED_SHA256.items():
        path = root / rel
        if not path.is_file():
            problems.append(f"{rel} not found")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            problems.append(f"{rel} is not the pinned WinSparkle build (SHA-256 mismatch)")

    rc = root / "WeaselServer" / "WeaselServer.rc"
    keys = _EDDSA.findall(read_text(rc)) if rc.is_file() else []
    if len(keys) != 1:
        problems.append(f'{rc.as_posix()}: expected one `EdDSAPub EDDSA {{"<key>"}}` line, '
                        f"found {len(keys)}")
    elif keys[0] == PLACEHOLDER:
        if release:
            problems.append("EdDSAPub is still the placeholder; a release needs the real "
                            "public key (docs/release/update-signing.md)")
        else:
            print("note: EdDSAPub is the placeholder (fine before release; --release fails)")
    else:
        try:
            raw = base64.b64decode(keys[0], validate=True)
        except (binascii.Error, ValueError):
            raw = b""
        if len(raw) != 32:
            problems.append("EdDSAPub is not a base64 Ed25519 public key (32 bytes)")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", nargs="?", type=Path, default=REPO / "weasel")
    ap.add_argument("--release", action="store_true",
                    help="also fail while EdDSAPub is the placeholder")
    args = ap.parse_args(argv)
    problems = check(args.root, args.release)
    for p in problems:
        print(f"error: {p}")
    if problems:
        return 1
    print("WinSparkle check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
