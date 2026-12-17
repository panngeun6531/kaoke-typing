import base64
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

import check_winsparkle as cw

TOOL = Path(__file__).resolve().parent.parent / "check_winsparkle.py"
REPO = TOOL.parent.parent
VALID_KEY = base64.b64encode(bytes(range(32))).decode()

VERSION_H = """#define WIN_SPARKLE_VERSION_MAJOR   {0}
#define WIN_SPARKLE_VERSION_MINOR   {1}
#define WIN_SPARKLE_VERSION_MICRO   {2}
"""
RC = """// resource script
#if !defined(AFX_RESOURCE_DLL) || defined(AFX_TARG_ENU)
FEEDURL APPCAST {{"https://example.invalid/appcast.xml"}}
{line}
#endif
"""


def make_tree(root: Path, version=(0, 9, 4), key=cw.PLACEHOLDER, rc_line=None,
              utf16=True) -> Path:
    (root / "include").mkdir(parents=True)
    (root / "include" / "winsparkle-version.h").write_text(VERSION_H.format(*version),
                                                           encoding="utf-8")
    (root / "WeaselServer").mkdir()
    line = rc_line if rc_line is not None else f'EdDSAPub EDDSA {{"{key}"}}'
    text = RC.format(line=line).replace("\n", "\r\n")
    rc = root / "WeaselServer" / "WeaselServer.rc"
    rc.write_bytes(b"\xff\xfe" + text.encode("utf-16-le") if utf16 else text.encode("utf-8"))
    return root


@pytest.fixture
def pinned(monkeypatch):
    """Fake binaries in the tree, pinned to their own hashes."""
    pins = {}

    def add(root: Path):
        for rel in cw.PINNED_SHA256:
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            data = f"fake {rel}".encode()
            p.write_bytes(data)
            pins[rel] = hashlib.sha256(data).hexdigest()
        monkeypatch.setattr(cw, "PINNED_SHA256", dict(pins))
        return root

    return add


def run(root, *args):
    return cw.main([str(root), *args])


def test_passes_with_09_and_placeholder_key(tmp_path, pinned, capsys):
    root = pinned(make_tree(tmp_path / "w"))
    assert run(root) == 0
    out = capsys.readouterr().out
    assert "placeholder" in out and "0.9.4" in out


@pytest.mark.parametrize("version", [(0, 6, 0), (0, 8, 3)])
def test_fails_below_09(tmp_path, pinned, version, capsys):
    root = pinned(make_tree(tmp_path / "w", version=version))
    assert run(root) == 1
    assert "0.9" in capsys.readouterr().out


def test_accepts_newer_major(tmp_path, pinned):
    assert run(pinned(make_tree(tmp_path / "w", version=(1, 0, 0)))) == 0


def test_fails_without_version_header(tmp_path, pinned):
    root = pinned(make_tree(tmp_path / "w"))
    (root / "include" / "winsparkle-version.h").unlink()
    assert run(root) == 1


def test_fails_without_eddsapub_line(tmp_path, pinned, capsys):
    root = pinned(make_tree(tmp_path / "w", rc_line="// no key here"))
    assert run(root) == 1
    assert "EdDSAPub EDDSA" in capsys.readouterr().out


def test_commented_out_key_does_not_count(tmp_path, pinned):
    root = pinned(make_tree(tmp_path / "w", rc_line=f'// EdDSAPub EDDSA {{"{VALID_KEY}"}}'))
    assert run(root) == 1


def test_release_rejects_placeholder(tmp_path, pinned, capsys):
    root = pinned(make_tree(tmp_path / "w"))
    assert run(root, "--release") == 1
    assert "placeholder" in capsys.readouterr().out


def test_release_accepts_real_key(tmp_path, pinned):
    assert run(pinned(make_tree(tmp_path / "w", key=VALID_KEY)), "--release") == 0


@pytest.mark.parametrize("key", ["not base64!", base64.b64encode(b"short").decode(), ""])
def test_malformed_key_fails_even_without_release(tmp_path, pinned, key):
    assert run(pinned(make_tree(tmp_path / "w", key=key))) == 1


def test_reads_utf8_rc_too(tmp_path, pinned):
    assert run(pinned(make_tree(tmp_path / "w", utf16=False))) == 0


def test_fails_when_a_binary_is_not_the_pinned_one(tmp_path, pinned, capsys):
    root = pinned(make_tree(tmp_path / "w"))
    (root / "output" / "WinSparkle.dll").write_bytes(b"winsparkle 0.6.0")
    assert run(root) == 1
    assert "output/WinSparkle.dll" in capsys.readouterr().out


def test_fails_when_a_binary_is_missing(tmp_path, pinned):
    root = pinned(make_tree(tmp_path / "w"))
    (root / "lib64" / "WinSparkle.lib").unlink()
    assert run(root) == 1


def test_cli_exit_codes(tmp_path):
    root = make_tree(tmp_path / "w", version=(0, 6, 0))
    r = subprocess.run([sys.executable, str(TOOL), str(root)], capture_output=True, text=True)
    assert r.returncode == 1


def test_repo_fork_passes_without_release():
    weasel = REPO / "weasel"
    if not (weasel / "weasel.sln").is_file():
        pytest.skip("weasel/ submodule not checked out")
    r = subprocess.run([sys.executable, str(TOOL), str(weasel)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
