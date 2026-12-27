"""Audio e microfono del Mac, con CoreAudio.

macOS non dà ai programmi il volume delle singole applicazioni: qui ci sono le uscite in uso e
i microfoni.
"""

import ctypes
import hashlib
import time
from ctypes import POINTER, byref, c_float, c_uint32, c_void_p

import objc

from .lingua import tr

_coreaudio = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
# Il volume "virtuale", che vale per tutti i canali insieme, lo aggiunge questa libreria.
ctypes.CDLL("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox")


class _Proprieta(ctypes.Structure):
    _fields_ = [("quale", c_uint32), ("ambito", c_uint32), ("elemento", c_uint32)]


_PP, _PN = POINTER(_Proprieta), POINTER(c_uint32)
_coreaudio.AudioObjectHasProperty.argtypes = [c_uint32, _PP]
_coreaudio.AudioObjectHasProperty.restype = ctypes.c_bool
_coreaudio.AudioObjectIsPropertySettable.argtypes = [c_uint32, _PP, POINTER(ctypes.c_ubyte)]
_coreaudio.AudioObjectGetPropertyDataSize.argtypes = [c_uint32, _PP, c_uint32, c_void_p, _PN]
_coreaudio.AudioObjectGetPropertyData.argtypes = [c_uint32, _PP, c_uint32, c_void_p, _PN, c_void_p]
_coreaudio.AudioObjectSetPropertyData.argtypes = [c_uint32, _PP, c_uint32, c_void_p, c_uint32, c_void_p]

SISTEMA = 1
TUTTO, USCITA, ENTRATA = "glob", "outp", "inpt"
VIRTUALE, VOLUME, MUTO = "vmvc", "volm", "mute"
# I dispositivi che esistono solo come programma, per esempio quello di Teams, o che ne uniscono altri.
FINTI = {int.from_bytes(t, "big") for t in (b"virt", b"grup")}
OBBEDISCE_ENTRO = 1  # secondi

# Ciò che il telefono può regolare: id -> (dispositivo, ambito), rifatto a ogni lettura.
_regolabili: dict[str, tuple[int, str]] = {}
# Chi non sa ammutolirsi si porta a zero: qui il volume da rimettere.
_prima: dict[tuple[int, str], float] = {}


def _proprieta(quale: str, ambito: str, elemento: int = 0):
    return byref(_Proprieta(*(int.from_bytes(t.encode(), "big") for t in (quale, ambito)), elemento))


def _leggi(oggetto: int, quale: str, ambito: str = TUTTO, tipo=c_uint32, elemento: int = 0):
    valore = tipo()
    misura = c_uint32(ctypes.sizeof(valore))
    esito = _coreaudio.AudioObjectGetPropertyData(
        oggetto, _proprieta(quale, ambito, elemento), 0, None, byref(misura), byref(valore)
    )
    return None if esito else valore.value


def _elenco(oggetto: int, quale: str, ambito: str = TUTTO) -> list[int]:
    misura, dove = c_uint32(), _proprieta(quale, ambito)
    if _coreaudio.AudioObjectGetPropertyDataSize(oggetto, dove, 0, None, byref(misura)) or not misura.value:
        return []
    valori = (c_uint32 * (misura.value // 4))()
    if _coreaudio.AudioObjectGetPropertyData(oggetto, dove, 0, None, byref(misura), valori):
        return []
    return list(valori[: misura.value // 4])


def _testo(oggetto: int, quale: str) -> str:
    puntatore = _leggi(oggetto, quale, tipo=c_void_p)
    if not puntatore:
        return ""
    testo = objc.objc_object(c_void_p=puntatore)
    risultato = str(testo)
    _rilascia(puntatore)
    return risultato


_corefoundation = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
_corefoundation.CFRelease.argtypes = [c_void_p]


def _rilascia(puntatore: int) -> None:
    _corefoundation.CFRelease(puntatore)


def _regolabile(oggetto: int, quale: str, ambito: str, elemento: int = 0) -> bool:
    dove, si = _proprieta(quale, ambito, elemento), ctypes.c_ubyte()
    return (
        _coreaudio.AudioObjectHasProperty(oggetto, dove)
        and not _coreaudio.AudioObjectIsPropertySettable(oggetto, dove, byref(si))
        and bool(si.value)
    )


def _scrivi(oggetto: int, quale: str, ambito: str, valore, elemento: int = 0) -> None:
    esito = _coreaudio.AudioObjectSetPropertyData(
        oggetto, _proprieta(quale, ambito, elemento), 0, None, ctypes.sizeof(valore), byref(valore)
    )
    if esito:
        raise OSError(tr(f"macOS non cambia il volume (errore {esito})", f"macOS does not change the volume (error {esito})"))


def _cursori(oggetto: int, ambito: str) -> list[tuple[str, int]]:
    """Le proprietà da regolare insieme: una sola, o una per canale nei dispositivi più semplici."""
    for quale in (VIRTUALE, VOLUME):
        if _regolabile(oggetto, quale, ambito):
            return [(quale, 0)]
    return [(VOLUME, canale) for canale in (1, 2) if _regolabile(oggetto, VOLUME, ambito, canale)]


def _livello(oggetto: int, ambito: str) -> float | None:
    letti = [_leggi(oggetto, quale, ambito, c_float, canale) for quale, canale in _cursori(oggetto, ambito)]
    letti = [v for v in letti if v is not None]
    return max(letti) if letti else None


def _imposta(oggetto: int, ambito: str, livello: float) -> None:
    for quale, canale in _cursori(oggetto, ambito):
        _scrivi(oggetto, quale, ambito, c_float(livello), canale)


def _comandabile(oggetto: int, ambito: str) -> bool:
    return _regolabile(oggetto, MUTO, ambito) or bool(_cursori(oggetto, ambito))


def _muto(oggetto: int, ambito: str) -> bool:
    if _regolabile(oggetto, MUTO, ambito):
        return bool(_leggi(oggetto, MUTO, ambito))
    return _livello(oggetto, ambito) == 0


def _ammutolisci(oggetto: int, ambito: str, muto: bool) -> None:
    if _regolabile(oggetto, MUTO, ambito):
        _scrivi(oggetto, MUTO, ambito, c_uint32(muto))
    elif muto:
        livello = _livello(oggetto, ambito)
        if livello:
            _prima[oggetto, ambito] = livello
        _imposta(oggetto, ambito, 0)
    elif _muto(oggetto, ambito):
        _imposta(oggetto, ambito, _prima.pop((oggetto, ambito), 0.5))


def _predefinito(ambito: str) -> int | None:
    return _leggi(SISTEMA, "dOut" if ambito == USCITA else "dIn ") or None


def _dispositivi(ambito: str) -> list[int]:
    """Quelli collegati, prima il predefinito."""
    principale = _predefinito(ambito)
    trovati = [d for d in _elenco(SISTEMA, "dev#") if _elenco(d, "stm#", ambito)]
    return sorted(trovati, key=lambda d: d != principale)


def _riga(dispositivo: int, ambito: str, dove: str) -> dict | None:
    livello = _livello(dispositivo, ambito)
    if livello is None:  # per esempio un monitor HDMI, che si regola dai suoi tasti
        return None
    id_ = hashlib.sha1(f"{ambito}|{_testo(dispositivo, 'uid ')}".encode()).hexdigest()[:12]
    _regolabili[id_] = (dispositivo, ambito)
    return {
        "id": id_,
        "nome": _testo(dispositivo, "lnam") or ("Uscita" if ambito == USCITA else "Microfono"),
        "dove": dove,
        "logo": None,
        "livello": round(livello * 100),
        "muto": _muto(dispositivo, ambito),
    }


def leggi_volumi() -> list[dict]:
    """L'uscita principale, le altre che stanno suonando e il microfono."""
    _regolabili.clear()
    principale, microfono = _predefinito(USCITA), _predefinito(ENTRATA)
    righe = [
        _riga(d, USCITA, "uscita principale" if d == principale else "uscita")
        for d in _dispositivi(USCITA)
        if d == principale or _leggi(d, "gone")
    ]
    if microfono:
        righe.append(_riga(microfono, ENTRATA, "microfono"))
    return [r for r in righe if r]


def imposta_volume(id_: str, livello: int) -> None:
    if id_ in _regolabili:
        _imposta(*_regolabili[id_], livello / 100)


def cambia_muto(id_: str) -> None:
    if id_ in _regolabili:
        _ammutolisci(*_regolabili[id_], not _muto(*_regolabili[id_]))


def audio_acceso() -> bool | None:
    uscita = _predefinito(USCITA)
    return not _muto(uscita, USCITA) if uscita and _comandabile(uscita, USCITA) else None


def accendi_audio(acceso: bool) -> None:
    _ammutolisci(_predefinito(USCITA), USCITA, not acceso)


def regola_audio(passo: int) -> tuple[int, bool] | None:
    """Sposta il volume dell'uscita principale e dice livello e muto. Alzarlo toglie il muto."""
    uscita = _predefinito(USCITA)
    if not uscita or _livello(uscita, USCITA) is None:
        return None
    if passo > 0 and _muto(uscita, USCITA):
        _ammutolisci(uscita, USCITA, False)
    livello = round((_livello(uscita, USCITA) or 0) * 100)
    if passo:
        livello = max(0, min(livello + passo, 100))
        _imposta(uscita, USCITA, livello / 100)
    return livello, _muto(uscita, USCITA)


def _microfoni() -> list[int]:
    """Quelli veri, più il predefinito: quelli finti dicono di spegnersi e restano accesi."""
    predefinito = _predefinito(ENTRATA)
    return [d for d in _dispositivi(ENTRATA) if d == predefinito or _leggi(d, "tran") not in FINTI]


def microfono_acceso() -> bool | None:
    """Vero se almeno un microfono è aperto: "spento" deve voler dire tutti spenti."""
    predefinito, tutti = _predefinito(ENTRATA), _microfoni()
    comandabili = [m for m in tutti if _comandabile(m, ENTRATA)]
    if not comandabili:
        return None
    # Se quello in uso non si può spegnere non si deve far credere che lo sia.
    return predefinito not in (None, *comandabili) or any(not _muto(m, ENTRATA) for m in comandabili)


def accendi_microfono(acceso: bool) -> None:
    cambiati = [m for m in _microfoni() if _comandabile(m, ENTRATA) and _muto(m, ENTRATA) == acceso]
    for microfono in cambiati:
        _ammutolisci(microfono, ENTRATA, not acceso)
    entro = time.monotonic() + OBBEDISCE_ENTRO
    while not acceso and microfono_acceso():
        if time.monotonic() > entro:  # meglio dirlo che lasciarne spenti solo alcuni
            for microfono in cambiati:
                _ammutolisci(microfono, ENTRATA, False)
            nome = _testo(_predefinito(ENTRATA) or 0, "lnam")
            raise OSError(
                tr(
                    f"{nome or 'il microfono'} non si può spegnere da qui",
                    f"{nome or 'the microphone'} cannot be turned off from here",
                )
            )
        time.sleep(0.05)
