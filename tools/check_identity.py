"""Scan a source tree for identities that belong to the real Weasel IME.

Kaoke Typing must coexist with Weasel, so none of Weasel's GUIDs, pipe/window
names, registry keys, data folders, binary names or Chinese language ids may
remain.

    python tools/check_identity.py <root> [<root> ...] [--allow <relpath> ...]
        [--allow-file tools/identity_allow.txt] [--skip-pattern <name> ...]

Exits 1 and prints every finding if anything legacy is left.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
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
    # 64-bit readers of the 32-bit setup's HKLM key use Software\WOW6432Node\Rime.
    "registry_rime": r"Software\\{1,2}(?:WOW6432Node\\{1,2})?Rime",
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
    "binary_dll": r'\bweasel(?:x64|ARM64X?|ARM|\$\(Platform\))?(?:\.(?:dll|ime)|\$\(TargetExt\))',
    # imesetup.cpp builds System32 paths as L"\\weasel" + ext / L"weaselARM64X" + ext.
    "binary_stem": r'(?-i:L"(?:\\\\)?weasel(?:x64|ARM64X?|ARM)?")',
    "binary_exe": r"\bWeasel(?:Server|Deployer|Setup)\.exe",
    "wer_key": r"LocalDumps\\+WeaselServer",
    # Log / crash-dump folder; librime's log cleanup deletes rime.weasel.* there.
    "log_dir": r"%TEMP%\\{1,2}rime\.weasel",
    # MSBuild output names (exes take their name from <ProjectName>/the vcxproj).
    "target_name": r"<TargetName>weasel",
    "project_name": r"<ProjectName>Weasel",
    "root_namespace": r"<RootNamespace>Weasel(?:Server|Deployer|Setup)\b",
    # Chinese LANGIDs: only meaningful in the language-registration files,
    # where Kaoke registers Lao (0x0454) only. zh-CN/TW/HK/SG/MO as hex with
    # any zero padding (0x804, 0x0804, 0x00000804), as decimal (2052, 1028,
    # 3076, 4100, 5124), as "0804:{CLSID}{PROFILE}" InstallLayoutOrTip strings,
    # as 8-digit HKL strings ("00000804", "E0200804") and as
    # MAKELANGID(LANG_CHINESE[_SIMPLIFIED|_TRADITIONAL], SUBLANG_CHINESE_*).
    "langid": (r"\b0x0*(?:804|404|c04|1004|1404)\b"
               r"|\b(?:2052|1028|3076|4100|5124)\b"
               r"|\"(?:0804|0404|0c04|1004|1404):\{"
               r"|\"[0-9a-f]{4}(?:0804|0404|0c04|1004|1404)\""
               r"|\bLANG_CHINESE(?:_SIMPLIFIED|_TRADITIONAL)?\b|\bSUBLANG_CHINESE_\w+"),
})

# Not a regex: evaluates each .vcxproj's effective output file name per
# configuration (TargetName/ProjectName/OutputFile) and flags weasel* outputs.
BUILD_OUTPUT = "build_output"
PATTERN_NAMES = frozenset(LEGACY_PATTERNS) | {BUILD_OUTPUT}

# The fork's language-registration files. A weasel tree (has weasel.sln)
# missing one of them is a finding, so a rename cannot disable `langid`.
REGISTRATION_FILES = frozenset({
    "WeaselSetup/imesetup.cpp",
    "include/KaokeUser.h",  # the "0454:{CLSID}{PROFILE}" language-list entry
    "WeaselTSF/Globals.h",
    "WeaselTSF/LanguageBar.cpp",
    "WeaselTSF/Register.cpp",
})

# Patterns that apply only to these files (path relative to the scanned root).
PATTERN_FILES: dict[str, frozenset[str]] = {
    # kaoke.nsi: installer/kaoke.nsi, scanned as the `installer` root.
    "langid": REGISTRATION_FILES | {"kaoke.nsi"},
}

EXTENSIONS = {".cpp", ".h", ".rc", ".nsi", ".bat", ".ps1", ".js", ".yaml",
              ".vcxproj", ".props", ".template", ".sln", ".def", ".lua"}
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


_MSBUILD_NS = "{http://schemas.microsoft.com/developer/msbuild/2003}"
_OUTPUT_TYPES = {"Application": ".exe", "DynamicLibrary": ".dll"}
_LEGACY_OUTPUT = re.compile(r"^weasel", re.IGNORECASE)


def _condition_matches(cond: str | None, config: str) -> bool:
    """`'$(Configuration)|$(Platform)'=='Release|x64'` style conditions only."""
    if not cond:
        return True
    m = re.search(r"==\s*'([^']*)'", cond)
    return m is not None and m.group(1).lower() == config.lower()


def vcxproj_outputs(text: str, stem: str) -> list[tuple[str, str]]:
    """(configuration, output file name) for every exe/dll configuration.

    Mirrors MSBuild just enough for these projects: the last matching
    <TargetName> wins (default $(ProjectName)), and a <Link><OutputFile>
    overrides the file the linker writes."""
    root = ET.fromstring(text.encode("utf-8"))
    ns = _MSBUILD_NS
    project_name = stem
    for pg in root.findall(ns + "PropertyGroup"):
        if pg.get("Condition") is None:
            for el in pg.findall(ns + "ProjectName"):
                project_name = (el.text or "").strip() or project_name
    configs = [pc.get("Include", "") for pc in root.iter(ns + "ProjectConfiguration")]
    result = []
    for cfg in configs:
        configuration, _, platform = cfg.partition("|")
        ctype = target = out_file = ext = None
        for pg in root.findall(ns + "PropertyGroup"):
            if not _condition_matches(pg.get("Condition"), cfg):
                continue
            for el in pg:
                tag = el.tag.replace(ns, "")
                if tag == "ConfigurationType":
                    ctype = (el.text or "").strip()
                elif tag == "TargetName":
                    target = (el.text or "").strip()
                elif tag == "TargetExt":
                    ext = (el.text or "").strip()
        if ctype not in _OUTPUT_TYPES:
            continue
        ext = ext or _OUTPUT_TYPES[ctype]
        for idg in root.findall(ns + "ItemDefinitionGroup"):
            if not _condition_matches(idg.get("Condition"), cfg):
                continue
            for el in idg.findall(f"{ns}Link/{ns}OutputFile"):
                out_file = (el.text or "").strip()

        def expand(s: str, target_name: str) -> str:
            for k, v in (("$(ProjectName)", project_name), ("$(MSBuildProjectName)", stem),
                         ("$(Platform)", platform), ("$(Configuration)", configuration),
                         ("$(TargetName)", target_name),
                         ("$(TargetExt)", ext)):
                s = s.replace(k, v)
            return s

        target_name = expand(target, "") if target else project_name
        name = expand(out_file, target_name) if out_file else target_name + ext
        result.append((cfg, re.split(r"[\\/]", name)[-1]))
    return result


def _check_vcxproj(rel: Path, text: str) -> list[Finding]:
    try:
        outputs = vcxproj_outputs(text, Path(rel).stem)
    except ET.ParseError:
        return []  # not MSBuild XML; the content patterns still apply
    found: dict[str, list[str]] = {}
    for cfg, name in outputs:
        if _LEGACY_OUTPUT.match(name):
            found.setdefault(name, []).append(cfg)
    return [Finding(rel, 1, BUILD_OUTPUT, f"builds {name} ({', '.join(cfgs)})")
            for name, cfgs in found.items()]


def scan(root: Path, allow: set[str], skip: frozenset[str] = frozenset()) -> list[Finding]:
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
                if name in skip:
                    continue
                files = PATTERN_FILES.get(name)
                if files is not None and rel.as_posix() not in files:
                    continue
                for m in rx.finditer(text):
                    ln = text.count("\n", 0, m.start()) + 1
                    found.add(Finding(rel, ln, name, lines[ln - 1].strip()))
            if full.suffix.lower() == ".vcxproj" and BUILD_OUTPUT not in skip:
                found.update(_check_vcxproj(rel, text))
    return sorted(found, key=lambda f: (f.path.as_posix(), f.line, f.pattern_name))


def read_allow_file(path: Path) -> list[str]:
    """One `<root dir name>/<path inside root>` per line; `#` starts a comment."""
    entries = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        entry = raw.split("#", 1)[0].strip().replace("\\", "/")
        if entry:
            entries.append(entry)
    return entries


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--allow", nargs="*", default=[], metavar="RELPATH",
                    help="path relative to every root to skip")
    ap.add_argument("--allow-file", action="append", default=[], type=Path,
                    metavar="FILE", help="file of <root name>/<relpath> lines to skip")
    ap.add_argument("--skip-pattern", action="append", default=[], metavar="NAME",
                    help="pattern name to not check (temporary waivers only)")
    args = ap.parse_args(argv)
    unknown = sorted(set(args.skip_pattern) - PATTERN_NAMES)
    if unknown:
        ap.error(f"unknown --skip-pattern {', '.join(unknown)}; "
                 f"known: {', '.join(sorted(PATTERN_NAMES))}")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    file_entries = [e for f in args.allow_file for e in read_allow_file(f)]
    skip = frozenset(args.skip_pattern)
    for name in sorted(skip):
        print(f"note: pattern '{name}' skipped (--skip-pattern)")
    total = 0
    for root in args.roots:
        if not root.is_dir():
            print(f"skip: {root} does not exist")
            continue
        allow = set(args.allow)
        prefix = root.resolve().name + "/"
        for entry in file_entries:
            if entry.startswith(prefix):
                rel = entry[len(prefix):]
                allow.add(rel)
                if (root / rel).is_file():
                    print(f"allowlisted: {root.as_posix()}/{rel}")
                else:
                    print(f"warning: stale allowlist entry {entry} (no such file)")
        if (root / "weasel.sln").is_file():
            # A renamed/moved registration file would silently disable `langid`.
            for rel in sorted(REGISTRATION_FILES):
                if not (root / rel).is_file():
                    total += 1
                    print(f"{root.as_posix()}/{rel}:0: [missing_file] "
                          f"registration file for pattern 'langid' not found")
        for f in scan(root, allow, skip):
            total += 1
            print(f"{root.as_posix()}/{f.path.as_posix()}:{f.line}: [{f.pattern_name}] {f.text}")
    if total:
        print(f"{total} legacy identity finding(s)")
        return 1
    print("identity check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
