import re

import pytest

import make_release_notes as mrn

SHA = "0123456789abcdef0123456789abcdef01234567"
FORK = "fedcba9876543210fedcba9876543210fedcba98"
REPO = "https://github.com/panngeun6531/kaoke-typing"
FORK_REPO = "https://github.com/panngeun6531/kaoke-weasel"


def test_notes_name_and_link_both_source_trees_at_their_commits():
    """L3: GPL-3 corresponding source = this repo and the fork, at exact commits."""
    notes = mrn.make_release_notes("1.2.3", SHA, FORK, "1.13.1")
    assert f"{REPO}/tree/{SHA}" in notes
    assert f"{FORK_REPO}/tree/{FORK}" in notes
    assert f"`{SHA}`" in notes and f"`{FORK}`" in notes
    assert f"{REPO}/blob/{SHA}/LICENSE" in notes
    assert f"{FORK_REPO}/blob/{FORK}/LICENSE.txt" in notes
    assert "GNU General Public License" in notes and "GPL-3.0" in notes
    assert f"{REPO}/tree/{SHA}/installer/third_party" in notes
    assert "https://github.com/rime/librime/tree/1.13.1" in notes
    # How to get the submodule too (GitHub's source archives lack it).
    assert f"git checkout {SHA}" in notes
    assert "git submodule update --init weasel" in notes


def test_notes_point_at_the_installer_and_the_signoff():
    notes = mrn.make_release_notes("1.2.3", SHA, FORK)
    assert "kaoke-typing-1.2.3-installer.exe" in notes
    assert "SHA256SUMS" in notes and "appcast.xml" in notes
    assert "More info" in notes and "Run anyway" in notes
    assert f"{REPO}/blob/{SHA}/docs/release/signoff/v1.2.3.md" in notes
    assert "librime" not in notes  # only with --librime-tag
    assert "ARM64" in notes  # T9: ARM64 hardware status is stated


def test_commits_are_normalised_full_shas():
    notes = mrn.make_release_notes("1.2.3", " " + SHA.upper() + "\n", FORK)
    assert f"{REPO}/tree/{SHA}" in notes
    for bad in ("abc1234", SHA[:-1], SHA + "0", "g" * 40, "", "HEAD", "main"):
        with pytest.raises(ValueError, match="40-character"):
            mrn.make_release_notes("1.2.3", bad, FORK)
        with pytest.raises(ValueError, match="40-character"):
            mrn.make_release_notes("1.2.3", SHA, bad)


@pytest.mark.parametrize("version", ["1.2", "v1.2.3", "1.2.3.4", "1.2.3-rc1", ""])
def test_rejects_bad_versions(version):
    with pytest.raises(ValueError, match="a.b.c"):
        mrn.make_release_notes(version, SHA, FORK)


def test_rejects_bad_librime_tag():
    with pytest.raises(ValueError):
        mrn.make_release_notes("1.2.3", SHA, FORK, "1.13.1 && rm")


def test_main_writes_the_file(tmp_path, capsys):
    out = tmp_path / "notes.md"
    assert mrn.main(["--version", "1.2.3", "--commit", SHA, "--fork-commit", FORK,
                     "--librime-tag", "1.13.1", "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text == mrn.make_release_notes("1.2.3", SHA, FORK, "1.13.1")
    assert mrn.main(["--version", "1.2.3", "--commit", "abc", "--fork-commit", FORK,
                     "--out", str(tmp_path / "x.md")]) == 1
    assert "40-character" in capsys.readouterr().err
    assert not (tmp_path / "x.md").exists()


def test_urls_match_the_repository_and_submodule():
    root = mrn.Path(__file__).resolve().parents[2]
    gitmodules = (root / ".gitmodules").read_text(encoding="utf-8")
    assert re.search(r"url = " + re.escape(mrn.FORK_URL) + r"(\.git)?\s", gitmodules)
    assert mrn.REPO_URL == REPO
