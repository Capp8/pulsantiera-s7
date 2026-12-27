"""Tasti acceso/spento: telecamera, microfono e audio."""

from . import MAC
from .lingua import tr
from .piattaforma import audio

if MAC:
    # macOS non lascia che un programma tolga la telecamera agli altri.
    def _telecamera_accesa() -> None:
        return None

    def _accendi_telecamera(_: bool) -> None:
        raise OSError(tr("su Mac la telecamera non si può spegnere", "the camera cannot be turned off on a Mac"))
else:
    from .telecamera_windows import accendi as _accendi_telecamera
    from .telecamera_windows import accesa as _telecamera_accesa

_INTERRUTTORI = {
    "telecamera": (_telecamera_accesa, _accendi_telecamera),
    "microfono": (audio.microfono_acceso, audio.accendi_microfono),
    "audio": (audio.audio_acceso, audio.accendi_audio),
}
NOMI = tuple(_INTERRUTTORI)


def acceso(nome: str) -> bool | None:
    """Vero, falso, o None se il dispositivo non c'è."""
    return _INTERRUTTORI[nome][0]()


def commuta(nome: str) -> None:
    ora = acceso(nome)
    if ora is None:
        if MAC and nome == "telecamera":
            raise OSError(tr("su Mac non si può", "not possible on a Mac"))
        raise OSError(tr("dispositivo non trovato", "device not found"))
    _INTERRUTTORI[nome][1](not ora)
