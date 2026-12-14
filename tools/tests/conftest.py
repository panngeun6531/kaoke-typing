import shutil
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
REPO = TOOLS.parent
LIBRIME = REPO / "librime"
sys.path.insert(0, str(TOOLS))


@pytest.fixture(scope="session")
def rime():
    """One librime engine for the whole test session (librime allows a single
    setup per process). The work dir is recreated so the user dict starts empty."""
    if not (LIBRIME / "dist" / "lib" / "rime.dll").is_file():
        pytest.skip("librime/ not found; run tools/get_librime.ps1")
    from rime_eval import prepare_workdir
    from rime_session import RimeSession

    work = REPO / "rime-work" / "pytest"
    if work.exists():
        shutil.rmtree(work)
    prepare_workdir(REPO / "schema", work)
    with RimeSession(LIBRIME, work) as session:
        yield session
