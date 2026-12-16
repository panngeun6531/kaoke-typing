"""Write the WinSparkle appcast.xml for one signed Kaoke Typing release.

    python tools/make_appcast.py --version 1.2.3 --installer kaoke-typing-1.2.3-installer.exe
        --signature <base64 from winsparkle-tool sign> --out appcast.xml

KaokeServer.exe reads the feed from
https://github.com/panngeun6531/kaoke-typing/releases/latest/download/appcast.xml
(``FEEDURL`` in weasel/WeaselServer/WeaselServer.rc), so the release job
uploads this file next to the installer. The enclosure points at the
installer in the ``v<version>`` release and carries its EdDSA signature
(``sparkle:edSignature``) and size; WinSparkle refuses an update whose
signature does not verify against the ``EdDSAPub`` key built into the server.

``sparkle:version`` is ``<version>.0``: the four-part FILE_VERSION that the
release build writes into KaokeServer.exe and WinSparkle compares against.
The signature is checked for shape only (base64 of 64 bytes); the release
job verifies it with ``winsparkle-tool verify`` before calling this.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import re
import sys
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import quoteattr, escape

REPO_URL = "https://github.com/panngeun6531/kaoke-typing"
FEED_URL = f"{REPO_URL}/releases/latest/download/appcast.xml"
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")


def installer_name(version: str) -> str:
    """The file name installer/kaoke.nsi writes for ``version``."""
    return f"kaoke-typing-{version}-installer.exe"


def check_signature(signature: str) -> str:
    """Return ``signature`` stripped; raise ValueError unless it is base64 of 64 bytes."""
    sig = signature.strip()
    try:
        raw = base64.b64decode(sig, validate=True)
    except (binascii.Error, ValueError) as e:
        raise ValueError(f"EdDSA signature is not base64: {e}") from None
    if len(raw) != 64:
        raise ValueError(f"EdDSA signature must be 64 bytes, got {len(raw)}")
    return sig


def make_appcast(version: str, length: int, signature: str,
                 pub_date: datetime | None = None) -> str:
    """Return the appcast XML for the installer of ``version`` (``a.b.c``)."""
    if not _VERSION.match(version):
        raise ValueError(f"version must be a.b.c, got {version!r}")
    if length <= 0:
        raise ValueError(f"installer length must be positive, got {length}")
    sig = check_signature(signature)
    tag = f"v{version}"
    url = f"{REPO_URL}/releases/download/{tag}/{installer_name(version)}"
    date = format_datetime(pub_date or datetime.now(timezone.utc))
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<rss version="2.0" xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle">\n'
        "  <channel>\n"
        "    <title>Kaoke Typing updates</title>\n"
        f"    <link>{escape(FEED_URL)}</link>\n"
        "    <description>Kaoke Typing update feed</description>\n"
        "    <language>en</language>\n"
        "    <item>\n"
        f"      <title>Kaoke Typing {escape(version)}</title>\n"
        f"      <sparkle:releaseNotesLink>{escape(f'{REPO_URL}/releases/tag/{tag}')}"
        "</sparkle:releaseNotesLink>\n"
        f"      <pubDate>{escape(date)}</pubDate>\n"
        f"      <enclosure url={quoteattr(url)}\n"
        f"                 sparkle:version={quoteattr(version + '.0')}\n"
        f"                 sparkle:shortVersionString={quoteattr(version)}\n"
        f"                 length={quoteattr(str(length))}\n"
        '                 type="application/octet-stream"\n'
        f"                 sparkle:edSignature={quoteattr(sig)}/>\n"
        "    </item>\n"
        "  </channel>\n"
        "</rss>\n"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True, help="a.b.c (the tag without 'v')")
    ap.add_argument("--installer", type=Path, required=True)
    ap.add_argument("--signature", required=True, help="base64 EdDSA signature of the installer")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.installer.name != installer_name(args.version):
        print(f"error: expected {installer_name(args.version)}, got {args.installer.name}",
              file=sys.stderr)
        return 1
    try:
        xml = make_appcast(args.version, args.installer.stat().st_size, args.signature)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    args.out.write_bytes(xml.encode("utf-8"))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
