import sys
from pathlib import Path

INSTALLER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(INSTALLER))
sys.path.insert(0, str(INSTALLER.parent / "tools"))
