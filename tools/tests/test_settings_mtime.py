"""fix-mtime: a user file rewritten within one second is rebuilt.

librime records each source file's last-write time in whole seconds
(``__build_info/timestamps``) and rebuilds only when it changes. KaokeSave's
WriteFileAtomic therefore gives a replaced user file a time in a later whole
second than the file it replaces. These tests prove both halves in real
librime: the same second is not rebuilt; KaokeSave's rule is. Each run is a
subprocess (librime allows one engine per process).
"""

import json
from pathlib import Path
import subprocess
import sys

import pytest

TOOLS = Path(__file__).resolve().parent.parent
REPO = TOOLS.parent
LIBRIME = REPO / "librime"
ENTER = REPO / "tests" / "settings" / "select_key_enter.custom.yaml"

sys.path.insert(0, str(TOOLS))
from rime_redeploy import HALF, NS, kaoke_mtime_ns, same_second_mtime_ns  # noqa: E402

needs_librime = pytest.mark.skipif(not (LIBRIME / "dist" / "lib" / "rime.dll").is_file(),
                                   reason="librime/ not found; run tools/get_librime.ps1")


def redeploy(tmp_path, mtime):
    hand = tmp_path / "hand.custom.yaml"
    hand.write_bytes(b'patch:\n  "menu/page_size": 7\n')
    cmd = [sys.executable, "-I", str(TOOLS / "rime_redeploy.py"), "--rime-dir", str(LIBRIME),
           "--work", str(tmp_path / "work"), "--first", str(ENTER), "--second", str(hand),
           "--mtime", mtime]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                         check=True, timeout=300).stdout
    return json.loads(out.strip().splitlines()[-1])


def test_kaoke_rule_is_a_later_whole_second():
    jitter = 1_000_000  # 1 ms, far more than librime's conversion blur
    for old in (5 * NS, 5 * NS + 1, 5 * NS + HALF - 1, 5 * NS + HALF,
                5 * NS + NS - 1):
        new = kaoke_mtime_ns(old, 0)
        assert new % NS == HALF  # the middle of a second
        # Whatever second `old` can be read as, `new` is read as a later one.
        assert (new - jitter) // NS > (old + jitter) // NS
        assert new - old < 3 * NS
    assert kaoke_mtime_ns(5 * NS, 9 * NS + 3) == 9 * NS + 3  # now wins when later
    assert same_second_mtime_ns(5 * NS + HALF) // NS == 5


@needs_librime
def test_same_second_rewrite_is_not_rebuilt(tmp_path):
    """The bug (PR #5 ARM64 smoke): librime keeps the stale build."""
    r = redeploy(tmp_path, "same-second")
    assert r["deployed"] == [True, True]
    assert r["lua_after_first"] is True
    assert r["recorded"] == r["second_mtime_s"]
    assert r["lua_after_second"] is True  # stale: still the Enter build


@needs_librime
def test_kaoke_rule_rebuilds(tmp_path):
    r = redeploy(tmp_path, "kaoke")
    assert r["deployed"] == [True, True]
    assert r["lua_after_first"] is True
    assert r["recorded"] == r["second_mtime_s"]
    assert r["lua_after_second"] is False
    assert r["page_size_7_after_second"] is True
