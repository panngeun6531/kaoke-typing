"""Doc2: README.md is for end users first (English and Lao), developers second."""
import re
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"


def text():
    return README.read_text(encoding="utf-8")


def test_end_user_topics_come_before_the_developer_section():
    t = text()
    dev = t.index("## For developers")
    for heading in ("## Download", "## Install", "## How to use it", "## Privacy",
                    "## Uninstall", "## Using it with Weasel", "## License", "## ພາສາລາວ"):
        assert heading in t, heading
        assert t.index(heading) < dev, heading


def test_end_user_facts():
    t = text()
    for needle in ("releases", "actions/workflows/build-installer.yml",      # download
                   "More info", "Run anyway",                                # SmartScreen
                   "Win + Space", "Space", "1**–**9", "Shift", "ABC",       # how to use
                   "%AppData%\\KaokeTyping",                                 # data / uninstall
                   "never leaves your computer", "off** by default",         # privacy
                   "GPL-3.0", "kaoke-weasel",
                   "<!-- letters:begin -->", "`kh", "Start menu → Kaoke Typing"):
        assert needle in t, needle


def test_lao_section_and_review_note():
    t = text()
    lao = t[t.index("## ພາສາລາວ"):t.index("## For developers")]
    assert len(re.findall(r"[຀-໿]", lao)) > 500   # real Lao text
    assert "native Lao speaker should" in lao and "review" in lao
    for needle in ("More info", "Run anyway", "Win + Space", "Shift", "%AppData%\\KaokeTyping",
                   "GPL-3.0", "Weasel"):
        assert needle in lao, needle


def test_badges_and_developer_links_kept():
    t = text()
    assert "actions/workflows/ci.yml/badge.svg" in t
    assert "actions/workflows/build-installer.yml/badge.svg" in t
    for link in re.findall(r"\]\(((?:docs|tools|installer)/[^)#]+)\)", t):
        assert (README.parent / link).exists(), link
    assert "git submodule update --init weasel" in t
    assert "pytest dict-builder/tests tools/tests installer/tests" in t


def test_store_apps_need_the_running_server():
    """T7: Store (AppContainer) apps never start the server; until it runs
    (sign-in, or a desktop app used Kaoke once) they type plain letters."""
    t = text()
    en = t[t.index("## How to use it"):t.index("## Privacy")]
    assert "**Store apps.**" in en
    for needle in ("Microsoft Store", "plain English letters", "sign in", "desktop app", "Notepad"):
        assert needle in en, needle
    lao = t[t.index("## ພາສາລາວ"):t.index("## For developers")]
    store = lao[lao.index("**ແອັບຈາກ Microsoft Store.**"):]
    store = store[:store.index("\n\n")]
    for needle in ("ຕົວອັກສອນອັງກິດ", "ເຂົ້າສູ່ລະບົບ", "Notepad", "ພິມລາວໄດ້"):
        assert needle in store, needle
