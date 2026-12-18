"""Pinned rime-prelude files and the generated ``default.yaml``.

Shared by tools/rime_eval.py (golden evaluation) and installer/prepare_data.py
(installer data) so both use the same files and the same ``default.yaml``.

The prelude (https://github.com/rime/rime-prelude, LGPL-3.0) provides
``default.yaml`` and the two files it ``__include``s/``__patch``es
(``key_bindings.yaml``, ``punctuation.yaml``). Every file is verified against
``PRELUDE_SHA256`` before use.
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PRELUDE_SHA = "cdda3e9a58eb8e980004c69daecd7692df48c02b"  # rime/rime-prelude, pinned
PRELUDE_BASE_URL = f"https://raw.githubusercontent.com/rime/rime-prelude/{PRELUDE_SHA}/"
PRELUDE_FILES = ("default.yaml", "key_bindings.yaml", "punctuation.yaml")
PRELUDE_SHA256 = {  # SHA-256 of each file at PRELUDE_SHA
    "default.yaml": "dc8df4f766185579d1d8b0a68447fc823d422f5d6d6cce605305e1a5515678b9",
    "key_bindings.yaml": "ee2476598b4cae89068b823868196eb07b5f72007a600814fe5804b39008b3ed",
    "punctuation.yaml": "d6f89592149098f0a2d0ed3e5c83f49adb6226cdf1d967b0bc0d293f4e5c496a",
}
# The only Lua files schema/lua may hold (installer and eval work dir ship just these).
SHIPPED_LUA = ("kaoke_space.lua",)

PRELUDE_CACHE = REPO / "rime-work" / "_cache" / PRELUDE_SHA[:12]

SCHEMA_ID = "lao_karaoke"


def check_prelude(name: str, data: bytes) -> None:
    expected = PRELUDE_SHA256[name]
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise RuntimeError(f"rime-prelude {name}: SHA-256 mismatch, expected {expected}, got {actual}")


def fetch_prelude(name: str, cache_dir: Path) -> bytes:
    """Return the pinned prelude file, verified against ``PRELUDE_SHA256``."""
    cached = cache_dir / name
    if cached.is_file():
        data = cached.read_bytes()
        try:
            check_prelude(name, data)
        except RuntimeError:
            cached.unlink()
            raise
        return data
    with urllib.request.urlopen(PRELUDE_BASE_URL + name, timeout=60) as resp:
        data = resp.read()
    check_prelude(name, data)  # never cache an unverified download
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    return data


def _top_level_block(lines: list[str], key: str) -> tuple[int, int]:
    """(start, end) of the one top-level ``key:`` block; raises ``ValueError``
    unless there is exactly one. ``end`` excludes trailing blank lines."""
    starts = [i for i, ln in enumerate(lines) if ln.rstrip("\r\n").rstrip() == f"{key}:"]
    if len(starts) != 1:
        raise ValueError(f"expected exactly one top-level '{key}:' block, found {len(starts)}")
    start = starts[0]
    end = start + 1
    while end < len(lines):
        ln = lines[end]
        if ln.strip() and not ln[0].isspace():  # next top-level key or comment
            break
        end += 1
    while end > start + 1 and not lines[end - 1].strip():  # keep blank separators
        end -= 1
    return start, end


def _newline(line: str) -> str:
    return "\r\n" if line.endswith("\r\n") else "\n"


def make_default_yaml(prelude_text: str) -> str:
    """Return the prelude ``default.yaml`` with ``schema_list`` set to lao_karaoke
    only and ``switcher/hotkeys`` empty.

    rime-prelude binds F4, Control+grave and Control+Shift+grave to RIME's
    schema menu, whose caption is Chinese. With Kaoke those keys opened that
    menu in Word and Excel instead of reaching the app, and Kaoke has a single
    schema to choose anyway (T3).

    Edits line by line (comments and order are kept). Raises ``ValueError``
    unless there is exactly one top-level ``schema_list:`` block, exactly one
    top-level ``switcher:`` block and exactly one ``hotkeys:`` list directly
    under it.
    """
    lines = prelude_text.splitlines(keepends=True)
    start, end = _top_level_block(lines, "schema_list")
    nl = _newline(lines[start])
    block = [lines[start].rstrip("\r\n") + nl, f"  - schema: {SCHEMA_ID}{nl}"]
    lines = lines[:start] + block + lines[end:]

    start, end = _top_level_block(lines, "switcher")
    keys = [i for i in range(start + 1, end) if lines[i].rstrip("\r\n").rstrip() == "  hotkeys:"]
    if len(keys) != 1:
        raise ValueError(f"expected exactly one 'switcher/hotkeys:' list, found {len(keys)}")
    key = keys[0]
    items = key + 1
    # The list's items: "  - x" (same indent as the key) or anything deeper.
    while items < end and (lines[items].startswith("  - ") or lines[items].startswith("   ")):
        items += 1
    lines[key:items] = [f"  hotkeys: []{_newline(lines[key])}"]
    return "".join(lines)
