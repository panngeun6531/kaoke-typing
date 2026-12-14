"""Drive librime (rime.dll) in-process through ctypes.

The librime Windows release assets ship ``rime.dll`` and the public headers
but no ``rime_api_console.exe``, so this module talks to the engine directly.
Struct layouts mirror ``dist/include/rime_api.h`` of librime 1.13.1. The
functions used are the plain C exports (``RimeSetup``, ``RimeProcessKey``, ...)
that rime.dll exports next to ``rime_get_api``; they are the same
implementation the RimeApi function table points to.

librime keeps global state: ``RimeSetup`` (logging + deployer paths) may run
only once per process. A later ``RimeSession`` in the same process skips setup
and re-initializes the engine with its own traits.
"""

from __future__ import annotations

import ctypes
import os
from ctypes import POINTER, Structure, c_char_p, c_int
from pathlib import Path

Bool = c_int
RimeSessionId = ctypes.c_size_t  # uintptr_t


class RimeTraits(Structure):
    _fields_ = [
        ("data_size", c_int),
        ("shared_data_dir", c_char_p),
        ("user_data_dir", c_char_p),
        ("distribution_name", c_char_p),
        ("distribution_code_name", c_char_p),
        ("distribution_version", c_char_p),
        ("app_name", c_char_p),
        ("modules", POINTER(c_char_p)),
        ("min_log_level", c_int),
        ("log_dir", c_char_p),
        ("prebuilt_data_dir", c_char_p),
        ("staging_dir", c_char_p),
    ]


class RimeComposition(Structure):
    _fields_ = [
        ("length", c_int),
        ("cursor_pos", c_int),
        ("sel_start", c_int),
        ("sel_end", c_int),
        ("preedit", c_char_p),
    ]


class RimeCandidate(Structure):
    _fields_ = [
        ("text", c_char_p),
        ("comment", c_char_p),
        ("reserved", ctypes.c_void_p),
    ]


class RimeMenu(Structure):
    _fields_ = [
        ("page_size", c_int),
        ("page_no", c_int),
        ("is_last_page", Bool),
        ("highlighted_candidate_index", c_int),
        ("num_candidates", c_int),
        ("candidates", POINTER(RimeCandidate)),
        ("select_keys", c_char_p),
    ]


class RimeCommit(Structure):
    _fields_ = [
        ("data_size", c_int),
        ("text", c_char_p),
    ]


class RimeContext(Structure):
    _fields_ = [
        ("data_size", c_int),
        ("composition", RimeComposition),
        ("menu", RimeMenu),
        ("commit_text_preview", c_char_p),
        ("select_labels", POINTER(c_char_p)),
    ]


class RimeStatus(Structure):
    _fields_ = [
        ("data_size", c_int),
        ("schema_id", c_char_p),
        ("schema_name", c_char_p),
        ("is_disabled", Bool),
        ("is_composing", Bool),
        ("is_ascii_mode", Bool),
        ("is_full_shape", Bool),
        ("is_simplified", Bool),
        ("is_traditional", Bool),
        ("is_ascii_punct", Bool),
    ]


def _struct_init(obj: Structure) -> Structure:
    """RIME_STRUCT_INIT: data_size = sizeof(Type) - sizeof(data_size)."""
    obj.data_size = ctypes.sizeof(type(obj)) - ctypes.sizeof(c_int)
    return obj


def _decode(raw: bytes | None) -> str:
    return raw.decode("utf-8") if raw else ""


_setup_done = False  # RimeSetup may only run once per process.


class RimeSession:
    """One librime engine + one input session on schema ``lao_karaoke``.

    ``rime_dir`` is the extracted librime folder (``dist/lib/rime.dll``);
    ``work`` is used as both shared and user data dir and must already hold
    the schema files (see ``rime_eval.prepare_workdir``).
    """

    def __init__(self, rime_dir: Path, work: Path, schema_id: str = "lao_karaoke",
                 min_log_level: int = 1) -> None:
        global _setup_done
        self.rime_dir = Path(rime_dir).resolve()
        self.work = Path(work).resolve()
        lib_dir = self.rime_dir / "dist" / "lib"
        dll_path = lib_dir / "rime.dll"
        if not dll_path.is_file():
            raise FileNotFoundError(f"rime.dll not found at {dll_path}")
        self._dll_dir = os.add_dll_directory(str(lib_dir))
        self._lib = ctypes.CDLL(str(dll_path))
        self._declare()

        self.work.mkdir(parents=True, exist_ok=True)
        log_dir = self.work / "log"
        log_dir.mkdir(exist_ok=True)
        # Keep the byte strings alive for as long as librime may read them.
        self._strings = [
            str(self.work).encode("utf-8"),
            str(log_dir).encode("utf-8"),
        ]
        traits = _struct_init(RimeTraits())
        traits.shared_data_dir = self._strings[0]
        traits.user_data_dir = self._strings[0]
        traits.distribution_name = b"Kaoke Typing"
        traits.distribution_code_name = b"kaoke-eval"
        traits.distribution_version = b"0.1.0"
        traits.app_name = b"rime.kaoke_eval"
        traits.min_log_level = min_log_level
        traits.log_dir = self._strings[1]
        self._traits = traits

        lib = self._lib
        if not _setup_done:
            lib.RimeSetup(ctypes.byref(traits))
            _setup_done = True
        lib.RimeInitialize(ctypes.byref(traits))
        if lib.RimeStartMaintenance(1):  # full_check=True
            lib.RimeJoinMaintenanceThread()
        self._session = lib.RimeCreateSession()
        if not self._session:
            self.close()
            raise RuntimeError("RimeCreateSession failed")
        if not lib.RimeSelectSchema(self._session, schema_id.encode("utf-8")):
            self.close()
            raise RuntimeError(f"RimeSelectSchema({schema_id!r}) failed")
        status = self.status()
        if status.get("schema_id") != schema_id:
            self.close()
            raise RuntimeError(
                f"schema {schema_id!r} not active (got {status.get('schema_id')!r}); "
                f"see logs in {log_dir}")

    def _declare(self) -> None:
        lib = self._lib
        sid = RimeSessionId
        sigs = {
            "RimeSetup": (None, [POINTER(RimeTraits)]),
            "RimeInitialize": (None, [POINTER(RimeTraits)]),
            "RimeFinalize": (None, []),
            "RimeStartMaintenance": (Bool, [Bool]),
            "RimeJoinMaintenanceThread": (None, []),
            "RimeCreateSession": (sid, []),
            "RimeDestroySession": (Bool, [sid]),
            "RimeSelectSchema": (Bool, [sid, c_char_p]),
            "RimeProcessKey": (Bool, [sid, c_int, c_int]),
            "RimeSimulateKeySequence": (Bool, [sid, c_char_p]),
            "RimeClearComposition": (None, [sid]),
            "RimeGetCommit": (Bool, [sid, POINTER(RimeCommit)]),
            "RimeFreeCommit": (Bool, [POINTER(RimeCommit)]),
            "RimeGetContext": (Bool, [sid, POINTER(RimeContext)]),
            "RimeFreeContext": (Bool, [POINTER(RimeContext)]),
            "RimeGetStatus": (Bool, [sid, POINTER(RimeStatus)]),
            "RimeFreeStatus": (Bool, [POINTER(RimeStatus)]),
            "RimeSetOption": (None, [sid, c_char_p, Bool]),
        }
        for name, (restype, argtypes) in sigs.items():
            fn = getattr(lib, name)
            fn.restype = restype
            fn.argtypes = argtypes

    # -- context manager -------------------------------------------------
    def __enter__(self) -> "RimeSession":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if getattr(self, "_lib", None) is None:
            return
        if self._session:
            self._lib.RimeDestroySession(self._session)
            self._session = 0
        self._lib.RimeFinalize()
        self._lib = None
        self._dll_dir.close()

    # -- low level -------------------------------------------------------
    def clear(self) -> None:
        """Start from a clean state: no composition, no unfetched commit text,
        and Lao (not ASCII) mode, since Shift toggles ascii_mode."""
        self._lib.RimeClearComposition(self._session)
        self.take_commit()
        self._lib.RimeSetOption(self._session, b"ascii_mode", 0)

    def simulate(self, keys: str) -> bool:
        return bool(self._lib.RimeSimulateKeySequence(self._session, keys.encode("utf-8")))

    def process_key(self, keycode: int, mask: int = 0) -> bool:
        """Send one key; True if librime handled it (False = app passthrough)."""
        return bool(self._lib.RimeProcessKey(self._session, keycode, mask))

    def take_commit(self) -> str:
        """Fetch (and clear) the text librime has committed so far."""
        commit = _struct_init(RimeCommit())
        if not self._lib.RimeGetCommit(self._session, ctypes.byref(commit)):
            return ""
        try:
            return _decode(commit.text)
        finally:
            self._lib.RimeFreeCommit(ctypes.byref(commit))

    def _current_menu(self) -> list[str]:
        ctx = _struct_init(RimeContext())
        if not self._lib.RimeGetContext(self._session, ctypes.byref(ctx)):
            return []
        try:
            menu = ctx.menu
            return [_decode(menu.candidates[i].text) for i in range(menu.num_candidates)]
        finally:
            self._lib.RimeFreeContext(ctypes.byref(ctx))

    def preedit(self) -> str:
        ctx = _struct_init(RimeContext())
        if not self._lib.RimeGetContext(self._session, ctypes.byref(ctx)):
            return ""
        try:
            return _decode(ctx.composition.preedit)
        finally:
            self._lib.RimeFreeContext(ctypes.byref(ctx))

    def status(self) -> dict:
        st = _struct_init(RimeStatus())
        if not self._lib.RimeGetStatus(self._session, ctypes.byref(st)):
            return {}
        try:
            return {
                "schema_id": _decode(st.schema_id),
                "is_composing": bool(st.is_composing),
                "is_ascii_mode": bool(st.is_ascii_mode),
            }
        finally:
            self._lib.RimeFreeStatus(ctypes.byref(st))

    def is_composing(self) -> bool:
        return bool(self.status().get("is_composing"))

    # -- high level ------------------------------------------------------
    def menu(self, keys: str) -> list[str]:
        """Candidate texts on the current page after typing ``keys``."""
        self.clear()
        self.simulate(keys)
        try:
            return self._current_menu()
        finally:
            self.clear()

    def first(self, keys: str) -> str:
        cands = self.menu(keys)
        return cands[0] if cands else ""

    def commit(self, keys: str) -> str:
        """Concatenated text committed by librime while typing ``keys``."""
        self.clear()
        self.simulate(keys)
        text = self.take_commit()
        self._lib.RimeClearComposition(self._session)
        return text
