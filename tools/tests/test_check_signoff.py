import re
import shutil

import pytest

import check_signoff as cs

ROOT = cs.ROOT
TEMPLATE = ROOT / cs.SIGNOFF_DIR / "TEMPLATE.md"
MANUAL = ROOT / cs.MANUAL_TEST


def sections():
    return cs.manual_test_sections(MANUAL.read_text(encoding="utf-8"))


def filled(version="1.2.3"):
    """The template, filled in the way a tester would."""
    t = TEMPLATE.read_text(encoding="utf-8")
    t = t.replace("Version: v<a.b.c>", f"Version: v{version}")
    t = t.replace("Tested build: <CI run URL or id>, installer SHA-256 <sha256>",
                  "Tested build: run 49761217660, installer SHA-256 " + "a" * 64)
    t = t.replace("Tester: <name>", "Tester: someone")
    t = t.replace("Date: <YYYY-MM-DD>", "Date: 2026-12-20")
    t = t.replace("Approver: <name>", "Approver: owner")
    t = t.replace("| <VM or PC name> | <Windows 10 Pro 22H2> | <19045.xxxx> | <x64> |",
                  "| vm-win10 | Windows 10 Pro 22H2 | 19045.5247 | x64 |")
    t = t.replace("| <VM or PC name> | <Windows 11 Pro 24H2> | <26100.xxxx> | <x64> |",
                  "| vm-win11 | Windows 11 Pro 24H2 | 26100.2605 | x64 |")
    t = t.replace("| <pass / n/a> | |", "| pass | |")
    t = t.replace("# Manual-test sign-off: Kaoke Typing v<a.b.c>",
                  f"# Manual-test sign-off: Kaoke Typing v{version}")
    return t


def test_template_lists_every_manual_test_section_in_order():
    t = TEMPLATE.read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+)\. ", t, re.M)
    assert rows == sections()
    assert sections()[0] == "0" and len(sections()) >= 14


def test_the_template_itself_is_not_a_signoff():
    problems = cs.check_signoff(TEMPLATE.read_text(encoding="utf-8"), "1.2.3", sections())
    text = "\n".join(problems)
    assert "placeholders left" in text
    assert "'Version:' is 'v<a.b.c>'" in text
    assert "result is '<pass / n/a>'" in text


def test_a_filled_in_copy_passes():
    assert cs.check_signoff(filled(), "1.2.3", sections()) == []


@pytest.mark.parametrize("old,new,expect", [
    ("Version: v1.2.3", "Version: v1.2.4", "expected 'v1.2.3'"),
    ("Tester: someone", "Tester:", "'Tester:' is missing"),
    ("Approver: owner\n", "\n", "'Approver:' is missing"),
    ("Date: 2026-12-20", "Date: 20/12/2026", "YYYY-MM-DD"),
    ("| vm-win10 | Windows 10 Pro 22H2 | 19045.5247 | x64 |\n", "", "no Windows 10 row"),
    ("| vm-win11 | Windows 11 Pro 24H2 | 26100.2605 | x64 |\n", "", "no Windows 11 row"),
])
def test_missing_or_wrong_fields_fail(old, new, expect):
    t = filled()
    assert old in t
    problems = cs.check_signoff(t.replace(old, new, 1), "1.2.3", sections())
    assert any(expect in p for p in problems), problems


def _row(t, n):
    m = re.search(r"^\| " + n + r"\. [^\n]*$", t, re.M)
    assert m
    return m.group(0)


def test_a_failed_section_refuses_the_release():
    t = filled()
    row = _row(t, "7")
    problems = cs.check_signoff(t.replace(row, row.replace("| pass |", "| fail |")), "1.2.3", sections())
    assert any("section 7: result is 'fail'" in p for p in problems)


def test_na_needs_a_reason():
    t = filled()
    row = _row(t, "4")
    bare = t.replace(row, row.replace("| pass | |", "| n/a | |"))
    assert any("section 4: 'n/a' needs a note" in p for p in cs.check_signoff(bare, "1.2.3", sections()))
    noted = t.replace(row, row.replace("| pass | |", "| N/A | no Weasel licence on the test VM |"))
    assert cs.check_signoff(noted, "1.2.3", sections()) == []


def test_a_missing_or_unknown_section_fails():
    t = filled()
    row = _row(t, "13")
    problems = cs.check_signoff(t.replace(row + "\n", ""), "1.2.3", sections())
    assert any("section 13 of docs/testing/manual-install-test.md has no row" in p for p in problems)
    problems = cs.check_signoff(t.replace(row, row + "\n| 99. extra | pass | |"), "1.2.3", sections())
    assert any("does not have: 99" in p for p in problems)


def test_comments_do_not_count():
    t = filled().replace("Tester: someone", "<!-- Tester: someone -->")
    assert any("'Tester:' is missing" in p for p in cs.check_signoff(t, "1.2.3", sections()))


def _repo(tmp_path):
    (tmp_path / cs.SIGNOFF_DIR).mkdir(parents=True)
    (tmp_path / cs.MANUAL_TEST).parent.mkdir(parents=True)
    shutil.copy(MANUAL, tmp_path / cs.MANUAL_TEST)
    return tmp_path


def test_main_refuses_without_the_file(tmp_path, capsys):
    root = _repo(tmp_path)
    assert cs.main(["--version", "1.2.3", "--root", str(root)]) == 1
    err = capsys.readouterr().err
    assert "no manual-test sign-off docs/release/signoff/v1.2.3.md" in err
    # The template does not count as any version's sign-off.
    shutil.copy(TEMPLATE, root / cs.SIGNOFF_DIR / "TEMPLATE.md")
    assert cs.main(["--version", "1.2.3", "--root", str(root)]) == 1


def test_main_accepts_a_complete_signoff(tmp_path, capsys):
    root = _repo(tmp_path)
    (root / cs.SIGNOFF_DIR / "v1.2.3.md").write_bytes(filled().encode("utf-8"))
    assert cs.main(["--version", "1.2.3", "--root", str(root)]) == 0
    assert "sign-off complete" in capsys.readouterr().out
    # ...only for its own version.
    assert cs.main(["--version", "1.2.4", "--root", str(root)]) == 1


def test_main_lists_problems(tmp_path, capsys):
    root = _repo(tmp_path)
    shutil.copy(TEMPLATE, root / cs.SIGNOFF_DIR / "v1.2.3.md")
    assert cs.main(["--version", "1.2.3", "--root", str(root)]) == 1
    assert "is not a complete sign-off" in capsys.readouterr().err


@pytest.mark.parametrize("version", ["v1.2.3", "1.2", "1.2.3/../x"])
def test_main_rejects_bad_versions(version, tmp_path):
    assert cs.main(["--version", version, "--root", str(_repo(tmp_path))]) == 1


def test_no_signoff_is_committed_for_an_unreleased_version_by_accident():
    """Only TEMPLATE.md and v<a.b.c>.md files live in the sign-off folder."""
    for f in (ROOT / cs.SIGNOFF_DIR).iterdir():
        assert f.name == "TEMPLATE.md" or re.fullmatch(r"v\d+\.\d+\.\d+\.md", f.name), f.name


def test_release_docs_require_the_signoff():
    doc = (ROOT / "docs" / "release" / "update-signing.md").read_text(encoding="utf-8")
    for needle in ("docs/release/signoff/v<a.b.c>.md", "docs/release/signoff/TEMPLATE.md",
                   "python tools/check_signoff.py --version <a.b.c>", "install-smoke"):
        assert needle in doc, needle
    manual = MANUAL.read_text(encoding="utf-8")
    assert "docs/release/signoff/v<a.b.c>.md" in manual
    assert "docs/release/signoff/TEMPLATE.md" in manual
