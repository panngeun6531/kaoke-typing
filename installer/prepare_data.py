"""Build the RIME data folder the installer packages.

Usage:
    python installer/prepare_data.py --out installer/build/data

Writes into ``--out``: our schema files, the pinned and SHA-256-verified
rime-prelude files (LGPL-3.0; ``default.yaml`` is the generated one with
``schema_list`` reduced to lao_karaoke), the fork's ``weasel.yaml`` (candidate
window style, Lao fonts) and ``licenses/`` (LICENSE, LICENSES.md, the
dictionary sources' licence texts and ``third_party/``: the notices and
licences of librime, rime-prelude, Boost and WinSparkle). ``schema/default.custom.yaml`` is never shipped: that file
belongs to the user and to Kaoke Settings.

``--out`` is wiped first, but only if it is empty or was written by this
script before (it holds ``OUT_MARKER``); anything else is refused.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

from prelude import (  # noqa: E402
    SHIPPED_LUA,
    PRELUDE_CACHE,
    PRELUDE_FILES,
    PRELUDE_SHA,
    PRELUDE_SHA256,
    check_prelude,
    fetch_prelude,
    make_default_yaml,
)

NEVER_SHIP = {"default.custom.yaml"}
REQUIRED_SCHEMA_FILES = (
    "lao_karaoke.schema.yaml",
    "lao_karaoke.dict.yaml",
    "lao_karaoke_abbrev.schema.yaml",
    "lao_karaoke_abbrev.dict.yaml",
    "lao_karaoke_letters.schema.yaml",
    "lao_karaoke_letters.dict.yaml",
)
SOURCES = REPO / "dict-builder" / "sources"
# Weasel's own config, deployed by KaokeDeployer; Kaoke's copy sets the fonts.
WEASEL_YAML = REPO / "weasel" / "output" / "data" / "weasel.yaml"
# Licence texts of the third-party software the installer ships (NOTICE.txt
# says which file covers what); copied to licenses/third_party/.
THIRD_PARTY = REPO / "installer" / "third_party"
# Marks a folder prepare() wrote, so a rerun may wipe it. installer/kaoke.nsi
# excludes it from the installer.
OUT_MARKER = ".kaoke-prepare-data"


def _reset_out(out: Path) -> None:
    """Empty ``out`` if it is empty or ours (holds ``OUT_MARKER``); else raise."""
    if out.exists():
        if not out.is_dir():
            raise RuntimeError(f"refusing to use {out}: not a directory")
        if any(out.iterdir()) and not (out / OUT_MARKER).is_file():
            raise RuntimeError(
                f"refusing to wipe {out}: it is not empty and was not written by "
                f"prepare_data.py (no {OUT_MARKER}); choose another --out")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / OUT_MARKER).write_text("written by installer/prepare_data.py; safe to delete\n",
                                  encoding="utf-8")


def prepare(out: Path, schema_dir: Path, prelude_dir: Path,
            weasel_yaml: Path | None = None) -> list[Path]:
    """Create ``out`` for packaging and return every file written.

    ``weasel_yaml`` defaults to ``WEASEL_YAML`` (the fork's). Before anything
    is written, raises ``FileNotFoundError`` if a required schema file or
    ``weasel_yaml`` is missing and ``RuntimeError`` if a prelude file in
    ``prelude_dir`` does not match ``PRELUDE_SHA256`` or ``out`` may not be
    wiped (see ``_reset_out``).
    """
    out, schema_dir, prelude_dir = Path(out), Path(schema_dir), Path(prelude_dir)
    weasel_yaml = Path(weasel_yaml) if weasel_yaml is not None else WEASEL_YAML
    missing = [n for n in REQUIRED_SCHEMA_FILES if not (schema_dir / n).is_file()]
    lua_dir = schema_dir / "lua"
    missing += [f"lua/{n}" for n in SHIPPED_LUA if not (lua_dir / n).is_file()]
    extra = sorted(p.name for p in lua_dir.iterdir()) if lua_dir.is_dir() else []
    extra = [n for n in extra if n not in SHIPPED_LUA]
    if extra:
        raise ValueError(f"unexpected file(s) in {lua_dir}: {', '.join(extra)} "
                         f"(only {', '.join(SHIPPED_LUA)} may ship)")
    if missing:
        raise FileNotFoundError(f"missing schema file(s) in {schema_dir}: {', '.join(missing)}")
    if not weasel_yaml.is_file():
        raise FileNotFoundError(f"weasel.yaml not found: {weasel_yaml}")
    prelude = {}
    for name in PRELUDE_FILES:
        data = (prelude_dir / name).read_bytes()
        check_prelude(name, data)
        prelude[name] = data
    prelude["default.yaml"] = make_default_yaml(prelude["default.yaml"].decode("utf-8")).encode("utf-8")

    _reset_out(out)
    written: list[Path] = [out / OUT_MARKER]
    for src in sorted(schema_dir.iterdir()):
        if src.is_file() and src.name not in NEVER_SHIP:
            shutil.copy2(src, out / src.name)
            written.append(out / src.name)
    (out / "lua").mkdir()
    for name in SHIPPED_LUA:
        shutil.copy2(lua_dir / name, out / "lua" / name)
        written.append(out / "lua" / name)
    for name, data in prelude.items():
        (out / name).write_bytes(data)
        written.append(out / name)
    shutil.copy2(weasel_yaml, out / "weasel.yaml")
    written.append(out / "weasel.yaml")

    lic = out / "licenses"
    lic.mkdir(exist_ok=True)
    for src, dst in ((REPO / "LICENSE", lic / "LICENSE"), (SOURCES / "LICENSES.md", lic / "LICENSES.md")):
        shutil.copy2(src, dst)
        written.append(dst)
    (lic / "licenses").mkdir(exist_ok=True)
    for src in sorted((SOURCES / "licenses").iterdir()):
        if src.is_file():
            shutil.copy2(src, lic / "licenses" / src.name)
            written.append(lic / "licenses" / src.name)
    (lic / "third_party").mkdir()
    for src in sorted(THIRD_PARTY.iterdir()):
        if src.is_file():
            shutil.copy2(src, lic / "third_party" / src.name)
            written.append(lic / "third_party" / src.name)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--schema-dir", type=Path, default=REPO / "schema")
    ap.add_argument("--prelude-cache", type=Path, default=PRELUDE_CACHE)
    ap.add_argument("--weasel-yaml", type=Path, default=None,
                    help=f"default: {WEASEL_YAML.relative_to(REPO).as_posix()}")
    args = ap.parse_args(argv)
    for name in PRELUDE_FILES:  # downloads (and verifies) what the cache lacks
        fetch_prelude(name, args.prelude_cache)
    files = prepare(args.out, args.schema_dir, args.prelude_cache, weasel_yaml=args.weasel_yaml)
    print(f"wrote {len(files)} files to {args.out} (rime-prelude {PRELUDE_SHA[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
