"""Type romanized Lao and see the candidate list, using real librime.

Usage:
    python tools/try_typing.py sabaidi khrit      # one line per word
    python tools/try_typing.py                    # interactive; empty line quits
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIBRIME = REPO / "librime"
sys.path.insert(0, str(REPO / "tools"))

from rime_eval import prepare_workdir  # noqa: E402
from rime_session import RimeSession  # noqa: E402


def _show(session: RimeSession, word: str) -> None:
    cands = "  ".join(f"{i + 1}.{c}" for i, c in enumerate(session.menu(word))) or "(no candidates)"
    print(f"{word:12} -> {cands}")


def main(argv: list[str] | None = None) -> int:
    words = sys.argv[1:] if argv is None else argv
    if not (LIBRIME / "dist" / "lib" / "rime.dll").is_file():
        print(f"error: rime.dll not found under {LIBRIME}; get it with: "
              "powershell -ExecutionPolicy Bypass -File tools/get_librime.ps1", file=sys.stderr)
        return 1
    work = REPO / "rime-work" / "try"
    prepare_workdir(REPO / "schema", work)
    with RimeSession(LIBRIME, work) as session:
        if words:
            for word in words:
                _show(session, word)
        else:
            while True:
                try:
                    word = input("> ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if not word:
                    break
                _show(session, word)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
