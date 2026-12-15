import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

import pytest
from PIL import Image, ImageFont

import make_icons

REPO = Path(__file__).resolve().parents[2]
BLUE = (0x1E, 0x5A, 0xA8)


def ico_sizes(path):
    with Image.open(path) as im:
        return im.info["sizes"]


def default_font(px):
    return ImageFont.load_default(px)


def fake_zip(font=b"FONT", license_text=b"SIL OPEN FONT LICENSE Version 1.1\n"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(make_icons.FONT_MEMBER, font)
        z.writestr(make_icons.LICENSE_MEMBER, license_text)
    return buf.getvalue()


@pytest.mark.parametrize("size", make_icons.SIZES)
def test_render_is_white_glyph_on_rounded_blue(size):
    im = make_icons.render(default_font, size)
    assert im.size == (size, size) and im.mode == "RGBA"
    assert im.getpixel((0, 0))[3] < 16  # rounded corner (antialiased) is transparent
    edge = im.getpixel((size // 2, max(1, size // 16)))  # top edge, inside the square
    assert edge[3] == 255 and all(abs(a - b) <= 2 for a, b in zip(edge[:3], BLUE))
    px = im.load()
    whites = sum(1 for x in range(size) for y in range(size)
                 if px[x, y][3] == 255 and min(px[x, y][:3]) >= 240)
    assert whites > 0  # the glyph


def test_make_ico_has_exactly_the_required_sizes(tmp_path):
    path = tmp_path / "x.ico"
    make_icons.make_ico(default_font, path)
    assert ico_sizes(path) == {(s, s) for s in make_icons.SIZES}
    assert make_icons.SIZES == (16, 20, 24, 32, 48, 256)


def test_read_font_zip(tmp_path):
    font, lic = make_icons.read_font_zip(fake_zip())
    assert font == b"FONT" and lic.startswith("SIL OPEN FONT LICENSE")


def test_fetch_rejects_tampered_download(tmp_path, monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"evil"))
    with pytest.raises(RuntimeError, match="SHA-256"):
        make_icons.fetch_font_zip(tmp_path)
    assert not list(tmp_path.iterdir())  # never cached


def test_fetch_rejects_and_deletes_tampered_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: pytest.fail("network"))
    (tmp_path / make_icons.FONT_ZIP_NAME).write_bytes(b"evil")
    with pytest.raises(RuntimeError, match="SHA-256"):
        make_icons.fetch_font_zip(tmp_path)
    assert not (tmp_path / make_icons.FONT_ZIP_NAME).exists()


def test_fetch_downloads_verifies_and_caches(tmp_path, monkeypatch):
    data = fake_zip()
    monkeypatch.setattr(make_icons, "FONT_ZIP_SHA256", hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: io.BytesIO(data))
    assert make_icons.fetch_font_zip(tmp_path) == data
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: pytest.fail("network"))
    assert make_icons.fetch_font_zip(tmp_path) == data  # from the cache


def test_committed_installer_icon_and_font_licence():
    ico = REPO / "installer" / "icons" / "kaoke.ico"
    assert ico_sizes(ico) == {(s, s) for s in make_icons.SIZES}
    lic = (REPO / "installer" / "icons" / "LICENSE-font.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE" in lic


def test_fork_icons_are_the_kaoke_icon():
    weasel = REPO / "weasel"
    if not (weasel / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")
    ico = (REPO / "installer" / "icons" / "kaoke.ico").read_bytes()
    for rel in make_icons.FORK_ICONS:
        assert (weasel / rel).read_bytes() == ico, rel
