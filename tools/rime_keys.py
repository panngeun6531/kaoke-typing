"""Type key sequences into real librime and print one JSON line per sequence.

Usage:
    python -I tools/rime_keys.py --rime-dir DIR --work DIR [--custom FILE] SEQ...

``work`` is prepared like tools/rime_eval.py does; FILE (if given) becomes
``work/lao_karaoke.custom.yaml``. Each line is
``{"keys": SEQ, "commit": str, "handled": bool, "menu": [str, ...]}``:
``handled`` is the result of the last key, ``menu`` the candidates on screen
after the sequence. The composition is cleared between sequences.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "dict-builder" / "src"))

_KEY = re.compile(r"\{[^}]*\}|.", re.S)
_SYMS = {"space": 0x20, "Return": 0xFF0D, "Tab": 0xFF09, "BackSpace": 0xFF08, "Escape": 0xFF1B,
         "Shift_L": 0xFFE1, "Shift_R": 0xFFE2, "equal": 0x3D, "minus": 0x2D, "grave": 0x60,
         "KP_Enter": 0xFF8D, "Left": 0xFF51, "Up": 0xFF52, "Right": 0xFF53, "Down": 0xFF54}
_MODS = {"Shift": 1, "Lock": 1 << 1, "Control": 4, "Alt": 8, "Release": 1 << 30}


def key_code(token: str) -> tuple[int, int]:
    """(keycode, modifier mask) of one simulate-syntax token such as ``{Release+Shift_L}``."""
    if not token.startswith("{"):
        return ord(token), 0
    *mods, name = token[1:-1].split("+")
    mask = 0
    for m in mods:
        if m not in _MODS:
            raise ValueError(f"unknown modifier {m!r} in key token {token!r}")
        mask |= _MODS[m]
    if name in _SYMS:
        return _SYMS[name], mask
    if len(name) != 1:
        raise ValueError(f"unknown key name {name!r} in key token {token!r}")
    return ord(name), mask


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rime-dir", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--custom", type=Path)
    ap.add_argument("seqs", nargs="+", metavar="SEQ")
    args = ap.parse_args(argv)

    from rime_eval import prepare_workdir, work_dir_problem
    from rime_session import RimeSession

    problem = work_dir_problem(args.work, REPO / "schema")
    if problem:
        print(f"error: {problem}, so it will not be deleted; "
              "delete it yourself or pass a different --work", file=sys.stderr)
        return 2
    if args.work.exists():
        shutil.rmtree(args.work)
    prepare_workdir(REPO / "schema", args.work)
    if args.custom:
        shutil.copy2(args.custom, args.work / "lao_karaoke.custom.yaml")
    sys.stdout.reconfigure(encoding="utf-8")
    with RimeSession(args.rime_dir, args.work) as s:
        for seq in args.seqs:
            s.clear()
            handled = False
            for key in _KEY.findall(seq):
                handled = s.process_key(*key_code(key))
            text = s.take_commit()
            menu = s._current_menu()
            s._lib.RimeClearComposition(s._session)
            s.take_commit()
            print(json.dumps({"keys": seq, "commit": text, "handled": handled, "menu": menu},
                             ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
