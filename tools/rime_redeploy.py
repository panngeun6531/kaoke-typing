"""Deploy twice in real librime, the way KaokeDeployer.exe does, and report
whether the second deploy rebuilt the schema.

Usage:
    python -I tools/rime_redeploy.py --rime-dir DIR --work DIR \\
        --first FILE --second FILE --mtime same-second|kaoke

``work`` is prepared like tools/rime_eval.py does. FILE ``--first`` becomes
``work/lao_karaoke.custom.yaml`` and is deployed (``RimeApi::deploy``, as
Configurator::DeployAndVerify calls it); then ``--second`` replaces it and
it is deployed again. ``--mtime`` sets the second file's last-write time:

* ``same-second``: in the same whole second as the first file (what a
  rewrite within one second gives without the fix);
* ``kaoke``: KaokeSave's rule (WriteFileAtomic): max(now, the middle of the
  whole second after the first file's time + 0.5 s).

The first file's time is put in the middle of its second, so the run does
not depend on where in a second it starts.

Prints one JSON line: ``{"deployed": [bool, bool], "lua_after_first": bool,
"lua_after_second": bool, "page_size_7_after_second": bool,
"recorded": int, "second_mtime_s": int}``.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "dict-builder" / "src"))

NS = 1_000_000_000
# RimeApi (rime_api.h, librime 1.13.1): after `int data_size`, function
# pointers in this order: setup, set_notification_handler, initialize,
# finalize, start_maintenance, is_maintenance_mode, join_maintenance_thread,
# deployer_initialize, prebuild, deploy, ...
API_DEPLOY = 9


HALF = NS // 2


def kaoke_mtime_ns(old_ns: int, now_ns: int) -> int:
    """KaokeSave's rule (LaterSecond in KaokeSave.cpp): the middle of the
    whole second after old + 0.5 s, or now if that is later. librime's
    time_t conversion can blur a time next to a second boundary by a few
    microseconds either way; this keeps half a second away from that."""
    return max(now_ns, ((old_ns + HALF) // NS + 1) * NS + HALF)


def same_second_mtime_ns(old_ns: int) -> int:
    """A later time within the same whole second: what a rewrite within one
    second gives without the fix (old_ns is the middle of its second)."""
    return (old_ns // NS) * NS + HALF + HALF // 2


def recorded_custom_time(built: str) -> int:
    for line in built.splitlines():
        if line.strip().startswith("lao_karaoke.custom:"):
            return int(line.split(":", 1)[1])
    return -1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rime-dir", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--first", type=Path, required=True)
    ap.add_argument("--second", type=Path, required=True)
    ap.add_argument("--mtime", choices=("same-second", "kaoke"), required=True)
    args = ap.parse_args(argv)

    from rime_eval import prepare_workdir, work_dir_problem
    from rime_session import RimeTraits, _struct_init

    problem = work_dir_problem(args.work, REPO / "schema")
    if problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.work.exists():
        shutil.rmtree(args.work)
    prepare_workdir(REPO / "schema", args.work)
    work = args.work.resolve()
    log_dir = work / "log"
    log_dir.mkdir(exist_ok=True)

    lib_dir = Path(args.rime_dir).resolve() / "dist" / "lib"
    dll_dir = os.add_dll_directory(str(lib_dir))
    lib = ctypes.CDLL(str(lib_dir / "rime.dll"))
    lib.rime_get_api.restype = ctypes.c_void_p
    lib.RimeSetup.argtypes = [ctypes.POINTER(RimeTraits)]
    lib.RimeDeployerInitialize.argtypes = [ctypes.POINTER(RimeTraits)]
    api = lib.rime_get_api()
    fns = ctypes.cast(api + ctypes.sizeof(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p))
    deploy = ctypes.CFUNCTYPE(ctypes.c_int)(fns[API_DEPLOY])

    strings = [str(work).encode("utf-8"), str(log_dir).encode("utf-8")]
    traits = _struct_init(RimeTraits())
    traits.shared_data_dir = strings[0]
    traits.user_data_dir = strings[0]
    traits.distribution_name = b"Kaoke Typing"
    traits.distribution_code_name = b"kaoke-redeploy"
    traits.distribution_version = b"0.1.0"
    traits.app_name = b"rime.kaoke_redeploy"
    traits.min_log_level = 2
    traits.log_dir = strings[1]
    lib.RimeSetup(ctypes.byref(traits))
    lib.RimeDeployerInitialize(ctypes.byref(traits))

    custom = work / "lao_karaoke.custom.yaml"
    built = work / "build" / "lao_karaoke.schema.yaml"
    try:
        custom.write_bytes(args.first.read_bytes())
        first_ns = (time.time_ns() // NS) * NS + HALF
        os.utime(custom, ns=(first_ns, first_ns))
        first_ok = bool(deploy())
        lua_first = "lua_processor" in built.read_text("utf-8")
        old_ns = custom.stat().st_mtime_ns
        custom.write_bytes(args.second.read_bytes())
        if args.mtime == "kaoke":
            new_ns = kaoke_mtime_ns(old_ns, time.time_ns())
        else:
            new_ns = same_second_mtime_ns(old_ns)
        os.utime(custom, ns=(new_ns, new_ns))
        second_ok = bool(deploy())
        text = built.read_text("utf-8")
    finally:
        lib.RimeFinalize()
        dll_dir.close()
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({
        "deployed": [first_ok, second_ok],
        "lua_after_first": lua_first,
        "lua_after_second": "lua_processor" in text,
        "page_size_7_after_second": "page_size: 7" in text,
        "recorded": recorded_custom_time(text),
        "second_mtime_s": new_ns // NS,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
