import base64
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import pytest

import make_appcast

SIG = base64.b64encode(bytes(range(64))).decode()
SPARKLE = "{http://www.andymatuschak.org/xml-namespaces/sparkle}"


def _enclosure(xml):
    root = ET.fromstring(xml.encode("utf-8"))
    items = root.findall("./channel/item")
    assert len(items) == 1
    return items[0].find("enclosure")


def test_enclosure_points_at_the_tagged_installer_and_carries_the_signature():
    xml = make_appcast.make_appcast("1.2.3", 12345, SIG,
                                    pub_date=datetime(2026, 12, 15, tzinfo=timezone.utc))
    enc = _enclosure(xml)
    assert enc.get("url") == ("https://github.com/panngeun6531/kaoke-typing/releases/download/"
                              "v1.2.3/kaoke-typing-1.2.3-installer.exe")
    assert enc.get(SPARKLE + "edSignature") == SIG
    assert enc.get("length") == "12345"
    assert enc.get(SPARKLE + "version") == "1.2.3.0"  # KaokeServer.exe FileVersion
    assert enc.get(SPARKLE + "shortVersionString") == "1.2.3"
    assert "Tue, 15 Dec 2026" in xml


def test_feed_link_matches_the_server_feed_url():
    assert make_appcast.FEED_URL == (
        "https://github.com/panngeun6531/kaoke-typing/releases/latest/download/appcast.xml")
    rc = make_appcast.Path(__file__).resolve().parents[2] / "weasel" / "WeaselServer" / "WeaselServer.rc"
    if not rc.is_file():
        pytest.skip("weasel submodule not checked out")
    assert f'FEEDURL APPCAST {{"{make_appcast.FEED_URL}"}}' in rc.read_bytes().decode("utf-16")


@pytest.mark.parametrize("version", ["1.2", "v1.2.3", "1.2.3.4", "1.2.3-rc1", ""])
def test_rejects_versions_other_than_a_b_c(version):
    with pytest.raises(ValueError, match="a.b.c"):
        make_appcast.make_appcast(version, 1, SIG)


@pytest.mark.parametrize("sig", ["", "not base64!", base64.b64encode(b"x" * 63).decode()])
def test_rejects_a_missing_or_malformed_signature(sig):
    with pytest.raises(ValueError, match="signature"):
        make_appcast.make_appcast("1.2.3", 1, sig)


def test_main_writes_the_file_and_checks_the_installer_name(tmp_path):
    exe = tmp_path / "kaoke-typing-1.2.3-installer.exe"
    exe.write_bytes(b"MZ" + b"\0" * 98)
    out = tmp_path / "appcast.xml"
    assert make_appcast.main(["--version", "1.2.3", "--installer", str(exe),
                              "--signature", SIG + "\n", "--out", str(out)]) == 0
    assert _enclosure(out.read_text(encoding="utf-8")).get("length") == "100"

    other = tmp_path / "kaoke-typing-1.2.4-installer.exe"
    other.write_bytes(b"MZ")
    assert make_appcast.main(["--version", "1.2.3", "--installer", str(other),
                              "--signature", SIG, "--out", str(tmp_path / "x.xml")]) == 1
    assert make_appcast.main(["--version", "1.2.3", "--installer", str(exe),
                              "--signature", "", "--out", str(tmp_path / "y.xml")]) == 1
    assert not (tmp_path / "y.xml").exists()
