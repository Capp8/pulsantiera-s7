"""Lo schermo aggiuntivo, che esiste solo per il telefono: lo crea il driver Virtual Display Driver.

Senza qualcuno che lo guarda sarebbe un posto dove le finestre si perdono: Windows lo tiene
staccato, e lo si attacca solo mentre il telefono lo mostra. Non servono diritti di amministratore.
"""

import asyncio
import ctypes
import json
import logging
import threading
import time
from contextlib import asynccontextmanager, suppress
from ctypes import wintypes
from pathlib import Path

from .schermo_windows import monitor_collegati, pixel_veri

log = logging.getLogger("uvicorn.error")

DRIVER = "Virtual Display Driver"
MISURA = (1920, 1080)  # quella dell'S7, così l'immagine non va ingrandita
RESTA = 120  # secondi dopo la chiusura: chi torna un attimo ai pulsanti ritrova le sue finestre
FILE_POSIZIONE = Path(__file__).parent.parent / "schermo.json"

_ATTACCATO, _PRINCIPALE = 0x1, 0x4
_POSIZIONE, _LARGHEZZA, _ALTEZZA, _FREQUENZA = 0x20, 0x80000, 0x100000, 0x400000
_RICORDA, _NON_ANCORA = 0x1, 0x10000000

_guardano = 0
_spegnimento: asyncio.TimerHandle | None = None
_uno_alla_volta = threading.Lock()  # chi torna mentre si spegne aspetta, e poi lo riaccende


class _Dispositivo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32), ("DeviceString", wintypes.WCHAR * 128),
        ("StateFlags", wintypes.DWORD), ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128),
    ]  # fmt: skip


class _Modo(ctypes.Structure):  # DEVMODEW, nella versione per gli schermi
    _fields_ = [
        ("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD), ("dmDriverVersion", wintypes.WORD),
        ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD), ("dmFields", wintypes.DWORD),
        ("dmPosition", wintypes.POINT), ("dmDisplayOrientation", wintypes.DWORD),
        ("dmDisplayFixedOutput", wintypes.DWORD), ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short),
        ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short),
        ("dmFormName", wintypes.WCHAR * 32), ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD),
        ("dmPelsWidth", wintypes.DWORD), ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD),
        ("dmDisplayFrequency", wintypes.DWORD), ("altro", wintypes.DWORD * 8),
    ]  # fmt: skip


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.EnumDisplayDevicesW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(_Dispositivo), wintypes.DWORD,
]  # fmt: skip
_user32.ChangeDisplaySettingsExW.argtypes = [
    wintypes.LPCWSTR, ctypes.POINTER(_Modo), wintypes.HWND, wintypes.DWORD, ctypes.c_void_p,
]  # fmt: skip
_user32.ChangeDisplaySettingsExW.restype = wintypes.LONG


def _cerca() -> tuple[str, int] | None:
    """Nome e stato dello schermo virtuale, che sia attaccato o no."""
    d = _Dispositivo(ctypes.sizeof(_Dispositivo))
    i = 0
    while _user32.EnumDisplayDevicesW(None, i, ctypes.byref(d), 0):
        if d.DeviceString == DRIVER:
            return d.DeviceName, d.StateFlags
        i += 1
    return None


def nome() -> str | None:
    """Come Windows chiama lo schermo virtuale, None se il driver non c'è."""
    trovato = _cerca()
    return trovato[0] if trovato else None


def _applica(quale: str, x: int, y: int, larghezza: int, altezza: int) -> None:
    modo = _Modo(dmSize=ctypes.sizeof(_Modo), dmPelsWidth=larghezza, dmPelsHeight=altezza)
    modo.dmPosition = wintypes.POINT(x, y)
    modo.dmFields = _POSIZIONE | _LARGHEZZA | _ALTEZZA
    if larghezza:
        modo.dmFields |= _FREQUENZA
        modo.dmDisplayFrequency = 60
    with pixel_veri():
        esito = _user32.ChangeDisplaySettingsExW(quale, ctypes.byref(modo), None, _RICORDA | _NON_ANCORA, None)
        if esito == 0:
            esito = _user32.ChangeDisplaySettingsExW(None, None, None, 0, None)
    if esito != 0:
        raise OSError(f"Windows non cambia lo schermo virtuale (errore {esito})")


def _posizione(monitor: dict[str, tuple[int, int, int, int]]) -> tuple[int, int]:
    """Dove l'utente l'aveva messo l'ultima volta, altrimenti a destra di tutti gli altri."""
    with suppress(OSError, ValueError, TypeError):
        x, y = json.loads(FILE_POSIZIONE.read_text(encoding="utf-8"))
        return int(x), int(y)
    return max(x + larghezza for x, _, larghezza, _ in monitor.values()), 0


def accendi() -> str:
    """Attacca lo schermo virtuale, se non lo è già, e aspetta che Windows lo mostri."""
    trovato = _cerca()
    if trovato is None:
        raise OSError("il driver dello schermo virtuale non c'è")
    quale, stato = trovato
    if not stato & _ATTACCATO:
        _applica(quale, *_posizione(monitor_collegati()), *MISURA)
        fine = time.monotonic() + 4
        while quale not in monitor_collegati():
            if time.monotonic() > fine:
                raise OSError("Windows non ha acceso lo schermo virtuale")
            time.sleep(0.1)
        log.info("schermo virtuale: acceso")
    return quale


def spegni() -> None:
    """Lo stacca: le finestre che conteneva tornano sugli altri schermi. Mai se è il principale."""
    trovato = _cerca()
    if trovato is None or not trovato[1] & _ATTACCATO or trovato[1] & _PRINCIPALE:
        return
    quale = trovato[0]
    if quale in (monitor := monitor_collegati()):
        with suppress(OSError):
            FILE_POSIZIONE.write_text(json.dumps(monitor[quale][:2]), encoding="utf-8")
    _applica(quale, 0, 0, 0, 0)
    log.info("schermo virtuale: spento")


def spegni_se_serve() -> None:
    """All'avvio e all'uscita: un guasto qui non deve fermare la pulsantiera."""
    try:
        spegni()
    except OSError as errore:
        log.warning("schermo virtuale: %s", errore)


@asynccontextmanager
async def acceso():
    """Lo schermo virtuale finché il telefono lo guarda, e ancora per un po'."""
    global _guardano, _spegnimento
    if _spegnimento:
        _spegnimento.cancel()
        _spegnimento = None
    _guardano += 1
    try:
        yield await asyncio.to_thread(_accendi_in_ordine)
    finally:
        _guardano -= 1
        if not _guardano:
            ciclo = asyncio.get_running_loop()
            _spegnimento = ciclo.call_later(RESTA, lambda: ciclo.run_in_executor(None, _spegni_se_solo))


def _accendi_in_ordine() -> str:
    with _uno_alla_volta:
        return accendi()


def _spegni_se_solo() -> None:
    with _uno_alla_volta:
        if not _guardano:
            spegni_se_serve()
