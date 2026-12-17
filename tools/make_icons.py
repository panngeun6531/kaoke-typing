"""Draw the Kaoke Typing icon: a white Lao "ກ" on a rounded #1E5AA8 square.

    python tools/make_icons.py [--out installer/icons] [--weasel weasel]

Writes ``kaoke.ico`` (16/20/24/32/48/256 px) and the font's licence
``LICENSE-font.txt`` into ``--out``. With ``--weasel`` it also copies the icon
over the fork's application/mode icons (``FORK_ICONS``).

The glyph comes from Noto Sans Lao Bold (SIL Open Font License 1.1), taken
from the pinned notofonts/lao release zip, verified against
``FONT_ZIP_SHA256`` before use and cached in ``build/_cache/fonts``.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent

FONT_ZIP_NAME = "NotoSansLao-v2.003.zip"
FONT_URL = ("https://github.com/notofonts/lao/releases/download/NotoSansLao-v2.003/"
            + FONT_ZIP_NAME)
FONT_ZIP_SHA256 = "5a87c31b1a40ef8147c1e84437e5f0ceba2d4dbbfc0b56a65821ad29870da8c0"
FONT_MEMBER = "NotoSansLao/full/ttf/NotoSansLao-Bold.ttf"
LICENSE_MEMBER = "OFL.txt"
CACHE = REPO / "build" / "_cache" / "fonts"

GLYPH = "ກ"  # ກ LAO LETTER KO
BACKGROUND = (0x1E, 0x5A, 0xA8, 255)  # #1E5AA8
FOREGROUND = (255, 255, 255, 255)
SIZES = (16, 20, 24, 32, 48, 256)
SUPERSAMPLE = 1024  # draw on a canvas this big, then downscale
CORNER = 0.20  # corner radius as a fraction of the side
GLYPH_HEIGHT = 0.58  # ink height of the glyph as a fraction of the side

# Fork icons replaced by kaoke.ico: app icon (server, deployer, TSF), "Lao
# mode" tray/language-bar icon, setup icon.
FORK_ICONS = ("resource/weasel.ico", "resource/zh.ico", "WeaselSetup/WeaselSetup.ico")

FontFactory = Callable[[int], ImageFont.FreeTypeFont]


def _check(data: bytes) -> None:
    actual = hashlib.sha256(data).hexdigest()
    if actual != FONT_ZIP_SHA256:
        raise RuntimeError(f"{FONT_ZIP_NAME}: SHA-256 mismatch, expected {FONT_ZIP_SHA256}, "
                           f"got {actual}")


def fetch_font_zip(cache_dir: Path = CACHE) -> bytes:
    """Return the pinned font zip, verified; a bad cached copy is deleted."""
    cached = Path(cache_dir) / FONT_ZIP_NAME
    if cached.is_file():
        data = cached.read_bytes()
        try:
            _check(data)
        except RuntimeError:
            cached.unlink()
            raise
        return data
    with urllib.request.urlopen(FONT_URL, timeout=120) as resp:
        data = resp.read()
    _check(data)  # never cache an unverified download
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    return data


def read_font_zip(data: bytes) -> tuple[bytes, str]:
    """(font file bytes, licence text) from the release zip."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read(FONT_MEMBER), z.read(LICENSE_MEMBER).decode("utf-8")


def render(font_for: FontFactory, size: int) -> Image.Image:
    """One RGBA icon image of ``size`` px; ``font_for(px)`` gives the font."""
    s = SUPERSAMPLE
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((0, 0, s - 1, s - 1), radius=round(s * CORNER), fill=BACKGROUND)
    # Scale the font so the glyph's ink is GLYPH_HEIGHT of the side, then
    # centre the ink box (not the advance box) in the square.
    probe = font_for(s // 2)
    l, t, r, b = draw.textbbox((0, 0), GLYPH, font=probe)
    font = font_for(max(1, round(s // 2 * GLYPH_HEIGHT * s / max(1, b - t))))
    l, t, r, b = draw.textbbox((0, 0), GLYPH, font=font)
    draw.text(((s - (r - l)) / 2 - l, (s - (b - t)) / 2 - t), GLYPH, font=font, fill=FOREGROUND)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def make_ico(font_for: FontFactory, path: Path) -> None:
    images = [render(font_for, n) for n in SIZES]
    path.parent.mkdir(parents=True, exist_ok=True)
    # BMP entries (not PNG) so every consumer (rc.exe, NSIS, old shells) reads all sizes.
    images[-1].save(path, format="ICO", sizes=[(n, n) for n in SIZES],
                    append_images=images[:-1], bitmap_format="bmp")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=REPO / "installer" / "icons")
    ap.add_argument("--weasel", type=Path, default=None,
                    help="fork root whose FORK_ICONS are replaced by kaoke.ico")
    ap.add_argument("--cache", type=Path, default=CACHE)
    args = ap.parse_args(argv)
    font_bytes, licence = read_font_zip(fetch_font_zip(args.cache))
    ico = args.out / "kaoke.ico"
    make_ico(lambda px: ImageFont.truetype(io.BytesIO(font_bytes), px), ico)
    (args.out / "LICENSE-font.txt").write_text(
        f"The glyph in kaoke.ico is drawn with Noto Sans Lao Bold\n"
        f"({FONT_URL}),\nlicensed as follows.\n\n{licence}", encoding="utf-8", newline="\n")
    print(f"wrote {ico}")
    if args.weasel:
        for rel in FORK_ICONS:
            shutil.copyfile(ico, args.weasel / rel)
            print(f"wrote {args.weasel / rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
