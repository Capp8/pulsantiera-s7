import sys
from pathlib import Path

if sys.stderr is None:  # avvio nascosto con pythonw: i messaggi vanno in un file
    registro = Path(__file__).parent.parent / "registro.log"
    sys.stdout = sys.stderr = open(registro, "w", encoding="utf-8", buffering=1)

from .server import avvia  # noqa: E402

avvia()
