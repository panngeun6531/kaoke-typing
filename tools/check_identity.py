"""Scan a source tree for identities that belong to the real Weasel IME.

Kaoke Typing must coexist with Weasel, so none of Weasel's GUIDs, pipe/window
names, registry keys, data folders or Chinese language ids may remain.

    python tools/check_identity.py <root> [<root> ...] [--allow <relpath> ...]

Exits 1 and prints every finding if anything legacy is left.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Weasel 0.17.4 WeaselTSF/Globals.cpp GUIDs that Weasel owns.
LEGACY_GUIDS = {
    "clsid": "A3F4CDED-B1E9-41EE-9CA6-7B4D0DE6CB0A",  # c_clsidTextService
    "guid_profile": "3D02CAB6-2B8E-4781-BA20-1C9267529467",  # c_guidProfile
    "guid_langbar": "341F9E3A-B8AD-499D-936C-48701E329FB2",  # c_guidLangBarItemButton
    "guid_display_attr": "2AC87E79-3260-4B32-9DEA-F8390976C20B",  # c_guidDisplayAttributeInput
    # Not in the Windows SDK; introduced by Weasel (rime/weasel #263), so it is Weasel's.
    "guid_ime_mode": "0BD899FC-A8F7-4B42-A96D-CEC7C50E0EAE",  # GUID_IME_MODE_PRESERVED_KEY
}


def guid_regex(guid: str) -> str:
    """Match a GUID as C++ struct initializer {0x..,0x..,0x..,{0x..*8}} (any
    case, any whitespace, optional leading zeros) or as dashed string."""
    p = guid.split("-")
    d1, d2, d3 = p[0], p[1], p[2]
    tail = p[3] + p[4]
    bytes_ = [tail[i:i + 2] for i in range(0, 16, 2)]
    def h(v: str) -> str:
        return r"0x0*" + v.lstrip("0") if v.strip("0") else r"0x0+"

    sep = r"\s*,\s*"
    struct = (r"\{\s*" + sep.join([h(d1), h(d2), h(d3)]) + sep
              + r"\{\s*" + sep.join(h(b) for b in bytes_) + r"\s*\}\s*\}")
    dashed = r"(?<![0-9a-f])" + "-".join(p) + r"(?![0-9a-f])"
    return f"(?:{struct}|{dashed})"


LEGACY_PATTERNS: dict[str, str] = {name: guid_regex(g) for name, g in LEGACY_GUIDS.items()}
LEGACY_PATTERNS.update({
    "pipe": r"WeaselNamedPipe",
    "ipc_window": r"WeaselIPCWindow",
    # C++ source escapes backslashes (Software\\Rime); .nsi/.bat do not.
    "registry_rime": r"Software\\{1,2}Rime",
    "appdata_rime": r"(?:%APPDATA%|\bAPPDATA\b)[^\r\n]{0,20}?\\{1,2}Rime",
    "uninstall_weasel": r"Uninstall\\{1,2}Weasel",
    "chinese_name": "小狼毫",
    # Process/system-wide objects that would collide with a running Weasel.
    "mutex": r"Weasel\w*Mutex",  # WeaselDeployerMutex, WeaselDeployerExclusiveMutex
    "server_mutex": r"\(WEASEL\)",  # one-instance server mutex "(WEASEL)Furandoru-..."
    "service_name": r"WeaselInputService",
    "window_class": r"WeaselUIClass",
    "code_name": r'#define\s+WEASEL_CODE_NAME\s+"Weasel"',
    "display_name": r'(?-i:\bL"Weasel")',  # get_weasel_ime_name() fallback
    # HKLM\...\CurrentVersion\Run autostart value: NSIS `Run" "WeaselServer"`
    # and batch `reg add ...\Run /v WeaselServer`.
    "run_value": r'\\Run"?\s+(?:/v\s+)?"?Weasel\w*',
    # Binaries installed into System32 / Program Files under Weasel's names.
    "binary_dll": r'\bweasel(?:x64|ARM64X?|\$\(Platform\))?(?:\.(?:dll|ime)|\$\(TargetExt\))',
    "binary_exe": r"\bWeasel(?:Server|Deployer|Setup)\.exe",
    "wer_key": r"LocalDumps\\+WeaselServer",
    # MSBuild output names (exes take their name from <ProjectName>/the vcxproj).
    "target_name": r"<TargetName>weasel",
    "project_name": r"<ProjectName>Weasel",
    # Chinese LANGIDs: only meaningful in the language-registration files.
    # also the "0804:{CLSID}{PROFILE}" profile strings used by imesetup.cpp
    "langid": r"\b0x0(?:804|404)\b|\"0(?:804|404):\{",
})

# Patterns that apply only to these files (path relative to the scanned root).
PATTERN_FILES: dict[str, frozenset[str]] = {
    "langid": frozenset({
        "WeaselSetup/imesetup.cpp",
        "WeaselTSF/Globals.h",
        "WeaselTSF/Register.cpp",
    }),
}

EXTENSIONS = {".cpp", ".h", ".rc", ".nsi", ".bat", ".ps1", ".js", ".yaml",
              ".vcxproj", ".props", ".template"}
SKIP_DIRS = {"librime", "boost", "test"}
SKIP_FILES = {"ctffunc.h"}  # Microsoft header (include/ctffunc.h upstream)

_COMPILED = {n: re.compile(p, re.IGNORECASE) for n, p in LEGACY_PATTERNS.items()}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    pattern_name: str
    text: str


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8", errors="replace").lstrip("﻿")


def scan(root: Path, allow: set[str]) -> list[Finding]:
    root = Path(root)
    found: set[Finding] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != ".git"]
        for fn in filenames:
            full = Path(dirpath) / fn
            if full.suffix.lower() not in EXTENSIONS or fn in SKIP_FILES:
                continue
            rel = full.relative_to(root)
            if rel.as_posix() in allow:
                continue
            text = read_text(full)
            lines = text.splitlines()
            for name, rx in _COMPILED.items():
                files = PATTERN_FILES.get(name)
                if files is not None and rel.as_posix() not in files:
                    continue
                for m in rx.finditer(text):
                    ln = text.count("\n", 0, m.start()) + 1
                    found.add(Finding(rel, ln, name, lines[ln - 1].strip()))
    return sorted(found, key=lambda f: (f.path.as_posix(), f.line, f.pattern_name))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--allow", nargs="*", default=[], metavar="RELPATH")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    allow = set(args.allow)
    total = 0
    for root in args.roots:
        if not root.is_dir():
            print(f"skip: {root} does not exist")
            continue
        if (root / "weasel.sln").is_file():
            # A renamed/moved registration file would silently disable `langid`.
            for name, files in PATTERN_FILES.items():
                for rel in sorted(files):
                    if not (root / rel).is_file():
                        total += 1
                        print(f"{root.as_posix()}/{rel}:0: [missing_file] "
                              f"registration file for pattern '{name}' not found")
        for f in scan(root, allow):
            total += 1
            print(f"{root.as_posix()}/{f.path.as_posix()}:{f.line}: [{f.pattern_name}] {f.text}")
    if total:
        print(f"{total} legacy identity finding(s)")
        return 1
    print("identity check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
