"""Loghi delle applicazioni, presi dai programmi installati sul PC."""

import hashlib
import io
import logging
import secrets

from PIL import Image

from . import MAC
from .com import nel_thread_com

if MAC:
    from .loghi_mac import immagine as icona
else:
    from .loghi_windows import immagine as icona

log = logging.getLogger("uvicorn.error")

LATO = 144  # 48 px sulla pagina, per uno schermo a densità 3-4

# Le chiavi sono imprevedibili: un altro sito non può scoprire quali app hai.
_sale = secrets.token_bytes(16)
_png: dict[str, bytes] = {}
_chiavi: dict[str, str | None] = {}
_prenotati: dict[str, str] = {}  # chiave -> programma, per gli elenchi lunghi


def _chiave(programma: str) -> str:
    return hashlib.sha256(_sale + programma.encode()).hexdigest()[:32]


def prenota(programma: str) -> str:
    """Chiave di un logo che sarà estratto solo quando il telefono lo chiede."""
    chiave = _chiave(programma)
    _prenotati[chiave] = programma
    return chiave


def logo_qui(programma: str) -> str | None:
    """Chiave del logo di un programma, o None.

    Va chiamata nel thread COM; da fuori si usa logo().
    """
    if programma in _chiavi:
        return _chiavi[programma]
    chiave = None
    try:
        immagine = icona(programma)
        # Alcune icone sono piccole al centro di un riquadro vuoto: si toglie il bordo.
        immagine = immagine.crop(immagine.getbbox() or (0, 0, *immagine.size))
        lato = max(immagine.size)
        quadro = Image.new("RGBA", (lato, lato))
        quadro.paste(immagine, ((lato - immagine.width) // 2, (lato - immagine.height) // 2))
        uscita = io.BytesIO()
        quadro.resize((LATO, LATO), Image.Resampling.LANCZOS).save(uscita, "PNG", optimize=True)
        chiave = _chiave(programma)
        _png[chiave] = uscita.getvalue()
    except Exception as errore:  # un logo mancante non deve fermare la pulsantiera
        log.warning("logo di %s non trovato: %s", programma, errore)
    _chiavi[programma] = chiave
    return chiave


logo = nel_thread_com(logo_qui)


def aggiungi(nome: str, dati: bytes) -> str:
    """Registra un logo già pronto (quelli dei siti) e ne restituisce la chiave."""
    chiave = _chiave(nome)
    _png[chiave] = dati
    return chiave


def png(chiave: str) -> bytes | None:
    if chiave not in _png and chiave in _prenotati:
        logo(_prenotati[chiave])
    return _png.get(chiave)
