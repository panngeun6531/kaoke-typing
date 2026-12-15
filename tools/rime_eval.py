"""Evaluate the lao_karaoke schema in real librime against tests/golden.tsv.

Usage:
    python tools/rime_eval.py [--rime-dir librime] --golden tests/golden.tsv [--min-top1 0.90]
                              [--min-seed-top1 1.0]

Reports every row whose first candidate is not the expected word, the top-1
rate per source (seed / helper / ...), and exits 1 when the ``seed`` top-1
rate is below ``--min-seed-top1`` (default 1.0: every seed row must pass), or
(with at least 200 rows) the ``helper`` rate is below ``--min-top1``.

``default.yaml`` comes from rime-prelude
(https://github.com/rime/rime-prelude, LGPL-3.0), together with the two
prelude files it ``__include``s/``__patch``es (``key_bindings.yaml`` and
``punctuation.yaml``, same repo, same LGPL-3.0 licence). Without them librime
fails to build ``default`` ("unresolved dependency: punctuation:/full_shape")
and then deploys no schema at all. They are downloaded at run time into the
work directory only. They are not part of this repo and are never copied into
schema/ (schema/ is what we ship; a RIME frontend such as Weasel provides
the prelude itself).
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "dict-builder" / "src"))

from kaoke_dict.tsv_files import GoldenRow, load_golden  # noqa: E402

PRELUDE_SHA = "cdda3e9a58eb8e980004c69daecd7692df48c02b"  # rime/rime-prelude, pinned
PRELUDE_BASE_URL = f"https://raw.githubusercontent.com/rime/rime-prelude/{PRELUDE_SHA}/"
PRELUDE_FILES = ("default.yaml", "key_bindings.yaml", "punctuation.yaml")
PRELUDE_SHA256 = {  # SHA-256 of each file at PRELUDE_SHA
    "default.yaml": "dc8df4f766185579d1d8b0a68447fc823d422f5d6d6cce605305e1a5515678b9",
    "key_bindings.yaml": "ee2476598b4cae89068b823868196eb07b5f72007a600814fe5804b39008b3ed",
    "punctuation.yaml": "d6f89592149098f0a2d0ed3e5c83f49adb6226cdf1d967b0bc0d293f4e5c496a",
}
PRELUDE_CACHE = REPO / "rime-work" / "_cache" / PRELUDE_SHA[:12]
HELPER_MIN_ROWS = 200
WORK_MARKER = ".rime-eval-work"


def _check_prelude(name: str, data: bytes) -> None:
    expected = PRELUDE_SHA256[name]
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise RuntimeError(f"rime-prelude {name}: SHA-256 mismatch, expected {expected}, got {actual}")


def _fetch_prelude(name: str, cache_dir: Path) -> bytes:
    """Return the pinned prelude file, verified against ``PRELUDE_SHA256``."""
    cached = cache_dir / name
    if cached.is_file():
        data = cached.read_bytes()
        try:
            _check_prelude(name, data)
        except RuntimeError:
            cached.unlink()
            raise
        return data
    with urllib.request.urlopen(PRELUDE_BASE_URL + name, timeout=60) as resp:
        data = resp.read()
    _check_prelude(name, data)  # never cache an unverified download
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    return data


def prepare_workdir(schema_dir: Path, work: Path, *, prelude_cache: Path = PRELUDE_CACHE) -> None:
    """Copy schema/* and rime-prelude's default.yaml (LGPL-3.0) into ``work``.

    ``default.yaml``'s own dependencies from rime-prelude are copied too.
    """
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    (work / WORK_MARKER).write_text("created by tools/rime_eval.py; safe to delete\n",
                                    encoding="utf-8")
    for src in sorted(Path(schema_dir).iterdir()):
        if src.is_file():
            shutil.copy2(src, work / src.name)
    for name in PRELUDE_FILES:
        (work / name).write_bytes(_fetch_prelude(name, Path(prelude_cache)))


def work_dir_problem(work: Path, schema_dir: Path) -> str | None:
    """Why ``work`` must not be wiped and recreated, or None if it is safe."""
    work, schema_dir = Path(work).resolve(), Path(schema_dir).resolve()
    for protected, name in ((REPO, "the repo root"), (schema_dir, "--schema-dir")):
        if work == protected or work in protected.parents:
            return f"--work {work} is {name} or one of its ancestors"
    if work.exists() and not (work / WORK_MARKER).is_file():
        return (f"--work {work} exists but has no {WORK_MARKER} marker, so it was "
                "not created by this tool")
    return None


def top1_rate(rows: list[GoldenRow], menus: list[list[str]]) -> float:
    """Share of rows whose first candidate equals the expected word."""
    if not rows:
        return 0.0
    hits = sum(1 for row, menu in zip(rows, menus) if menu and menu[0] == row.expected)
    return hits / len(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rime-dir", type=Path, default=REPO / "librime",
                    help="extracted librime release (contains dist/lib/rime.dll)")
    ap.add_argument("--golden", type=Path, required=True)
    ap.add_argument("--min-top1", type=float, default=0.90,
                    help="minimum top-1 rate of helper rows")
    ap.add_argument("--min-seed-top1", type=float, default=1.0,
                    help="minimum top-1 rate of seed rows (default 1.0)")
    ap.add_argument("--schema-dir", type=Path, default=REPO / "schema")
    ap.add_argument("--work", type=Path, default=REPO / "rime-work" / "eval",
                    help="scratch RIME data dir (recreated on every run)")
    args = ap.parse_args(argv)

    from rime_session import RimeSession

    problem = work_dir_problem(args.work, args.schema_dir)
    if problem:
        print(f"error: {problem}, so it will not be deleted; "
              "delete it yourself or pass a different --work", file=sys.stderr)
        return 2
    rows = load_golden(args.golden)
    if args.work.exists():
        shutil.rmtree(args.work)
    prepare_workdir(args.schema_dir, args.work)
    with RimeSession(args.rime_dir, args.work) as rime:
        menus = [rime.menu(row.input) for row in rows]

    by_source: dict[str, list[int]] = defaultdict(list)
    for i, row in enumerate(rows):
        by_source[row.source].append(i)
        menu = menus[i]
        if not (menu and menu[0] == row.expected):
            print(f"MISS\t{row.input}\t{row.expected}\t{' '.join(menu[:3]) or '-'}")

    for source in sorted(by_source):
        idx = by_source[source]
        rate = top1_rate([rows[i] for i in idx], [menus[i] for i in idx])
        print(f"{source}: top-1 {rate:.3f} ({round(rate * len(idx))}/{len(idx)})")

    status = 0
    seed = by_source.get("seed", [])
    if seed:
        rate = top1_rate([rows[i] for i in seed], [menus[i] for i in seed])
        if rate < args.min_seed_top1:
            print(f"FAIL: seed top-1 {rate:.3f} < {args.min_seed_top1}")
            status = 1
    helper = by_source.get("helper", [])
    if len(helper) >= HELPER_MIN_ROWS:
        rate = top1_rate([rows[i] for i in helper], [menus[i] for i in helper])
        if rate < args.min_top1:
            print(f"FAIL: helper top-1 {rate:.3f} < {args.min_top1}")
            status = 1
    else:
        print(f"::warning::helper rows: {len(helper)} (< {HELPER_MIN_ROWS}); release gate not enforced")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
