"""Build the RIME data folder the installer packages.

Usage:
    python installer/prepare_data.py --out installer/build/data

Writes into ``--out``: our schema files, the pinned and SHA-256-verified
rime-prelude files (LGPL-3.0; ``default.yaml`` is the generated one with
``schema_list`` reduced to lao_karaoke) and ``licenses/`` (LICENSE,
LICENSES.md and the licence texts). ``schema/default.custom.yaml`` is never
shipped: that file belongs to the user and to Kaoke Settings.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

from prelude import (  # noqa: E402
    PRELUDE_CACHE,
    PRELUDE_FILES,
    PRELUDE_SHA,
    PRELUDE_SHA256,
    _check_prelude,
    _fetch_prelude,
    make_default_yaml,
)

NEVER_SHIP = {"default.custom.yaml"}
SOURCES = REPO / "dict-builder" / "sources"


def prepare(out: Path, schema_dir: Path, prelude_dir: Path) -> list[Path]:
    """Create ``out`` for packaging and return every file written.

    Raises ``RuntimeError`` (before writing anything) if a prelude file in
    ``prelude_dir`` does not match ``PRELUDE_SHA256``.
    """
    out, schema_dir, prelude_dir = Path(out), Path(schema_dir), Path(prelude_dir)
    prelude = {}
    for name in PRELUDE_FILES:
        data = (prelude_dir / name).read_bytes()
        _check_prelude(name, data)
        prelude[name] = data
    prelude["default.yaml"] = make_default_yaml(prelude["default.yaml"].decode("utf-8")).encode("utf-8")

    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for src in sorted(schema_dir.iterdir()):
        if src.is_file() and src.name not in NEVER_SHIP:
            shutil.copy2(src, out / src.name)
            written.append(out / src.name)
    for name, data in prelude.items():
        (out / name).write_bytes(data)
        written.append(out / name)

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
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--schema-dir", type=Path, default=REPO / "schema")
    ap.add_argument("--prelude-cache", type=Path, default=PRELUDE_CACHE)
    args = ap.parse_args(argv)
    for name in PRELUDE_FILES:  # downloads (and verifies) what the cache lacks
        _fetch_prelude(name, args.prelude_cache)
    files = prepare(args.out, args.schema_dir, args.prelude_cache)
    print(f"wrote {len(files)} files to {args.out} (rime-prelude {PRELUDE_SHA[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
