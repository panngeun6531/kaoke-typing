"""Check the file list of a built Kaoke Typing installer against the plan's rules.

    7z l -slt kaoke-typing-<v>-installer.exe > listing.txt
    python tools/check_installer.py listing.txt

Fails (exit 1) if a required file is missing (the Kaoke binaries, the four
schema/dictionary files, the generated default.yaml with the prelude files,
weasel.yaml, the licences) or if anything that must never ship is present:
``*.ime``, Weasel-named binaries, plum / rime-install.bat, curl, 7-Zip,
OpenCC, Weasel's preview images, librime test data, rime-work/,
default.custom.yaml, build.bat's placeholder data, prepare_data.py's marker.

Only file names and folder names are compared (case-insensitive), because
7-Zip shows NSIS paths relative to each ``SetOutPath``.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = {
    # binaries (installer/kaoke.nsi)
    "kaoke.dll", "kaokex64.dll", "kaokearm.dll", "kaokearm64.dll", "kaokearm64x.dll",
    "kaokeserver.exe", "kaokedeployer.exe", "kaokesetup.exe", "rime.dll", "winsparkle.dll",
    "kaoketable.html",
    # RIME data (installer/prepare_data.py)
    "lao_karaoke.schema.yaml", "lao_karaoke.dict.yaml",
    "lao_karaoke_abbrev.schema.yaml", "lao_karaoke_abbrev.dict.yaml",
    "lao_karaoke_letters.schema.yaml", "lao_karaoke_letters.dict.yaml",
    "default.yaml", "key_bindings.yaml", "punctuation.yaml", "weasel.yaml",
    # licences
    "license", "licenses.md", "notice.txt", "librime-license.txt", "boost-license_1_0.txt",
    "winsparkle-copying.txt", "winsparkle-expat-copying.txt", "rime-prelude-license.txt",
    # what rime.dll and WinSparkle.dll contain (installer/third_party/NOTICE.txt)
    "yaml-cpp-license.txt",
    "leveldb-license.txt",
    "glog-copying.txt",
    "marisa-trie-copying.txt",
    "opencc-license.txt",
    "rapidjson-license.txt",
    "darts-clone-copying.txt",
    "librime-lua-license.txt",
    "lua-license.txt",
    "librime-predict-license.txt",
    "wxwidgets-licence.txt",
    "openssl-license.txt",
    "ed25519-license.txt",
}
FORBIDDEN_NAMES = {
    "rime-install.bat", "rime-install-config.bat", "install.bat", "uninstall.bat", "install.nsi",
    "curl.exe", "curl-ca-bundle.crt", "copying-curl.txt", "7z.exe", "7z.dll", "7-zip-license.txt",
    "default.custom.yaml", "essay.txt", ".kaoke-prepare-data",
    "rime.lua",  # librime-lua runs a rime.lua on its own
}
FORBIDDEN_DIRS = {"opencc", "preview", "plum", "rime-work", "librime", "test", "tests"}
FORBIDDEN_PATTERNS = (
    re.compile(r".*\.ime$"),
    re.compile(r"^weasel.*\.(dll|exe)$"),
    re.compile(r".*\.ocd2?$"),
    re.compile(r".*\.pdb$"),
)


LUA_PATH = "data/lua/kaoke_space.lua"


def LUA_OK(parts: list[str]) -> bool:
    """True if the (lower-cased) path parts end in data/lua/kaoke_space.lua."""
    return parts[-3:] == LUA_PATH.split("/")


def read_listing(text: str) -> list[str]:
    """Paths from ``7z l -slt`` output (the archive's own entry is skipped)."""
    paths, started = [], False
    for line in text.splitlines():
        if line.strip() == "----------":
            started = True
            continue
        if started and line.startswith("Path = "):
            paths.append(line[len("Path = "):].strip())
    return paths


def check(paths: list[str]) -> list[str]:
    problems = []
    names = set()
    lua_paths = [[s for s in re.split(r"[\\/]", p.lower()) if s] for p in paths]
    for p in paths:
        parts = [s for s in re.split(r"[\\/]", p.lower()) if s]
        if not parts:
            continue
        name = parts[-1]
        names.add(name)
        if name.endswith(".lua") and name != "rime.lua" and not LUA_OK(parts):
            problems.append(f"must not ship: {p}")
        elif name in FORBIDDEN_NAMES or any(rx.match(name) for rx in FORBIDDEN_PATTERNS):
            problems.append(f"must not ship: {p}")
        elif FORBIDDEN_DIRS.intersection(parts[:-1]):
            problems.append(f"must not ship (folder): {p}")
    if not any(LUA_OK(s) for s in lua_paths):
        problems.append(f"missing: {LUA_PATH}")
    for name in sorted(REQUIRED - names):
        problems.append(f"missing: {name}")
    return problems


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    paths = read_listing(Path(argv[0]).read_text(encoding="utf-8", errors="replace"))
    if not paths:
        print("error: no files in the listing", file=sys.stderr)
        return 1
    problems = check(paths)
    for p in problems:
        print(p)
    if problems:
        return 1
    print(f"installer check passed ({len(paths)} entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
