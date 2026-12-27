"""I tocchi diventano tocchi veri di Windows."""

import ctypes
from ctypes import wintypes

from .schermo_windows import pixel_veri
from .tocco import DITA

_TOCCO = 2


class _Puntatore(ctypes.Structure):
    _fields_ = [
        ("pointerType", wintypes.DWORD), ("pointerId", wintypes.UINT), ("frameId", wintypes.UINT),
        ("pointerFlags", wintypes.UINT), ("sourceDevice", wintypes.HANDLE), ("hwndTarget", wintypes.HWND),
        ("ptPixelLocation", wintypes.POINT), ("ptHimetricLocation", wintypes.POINT),
        ("ptPixelLocationRaw", wintypes.POINT), ("ptHimetricLocationRaw", wintypes.POINT),
        ("dwTime", wintypes.DWORD), ("historyCount", wintypes.UINT), ("InputData", ctypes.c_int),
        ("dwKeyStates", wintypes.DWORD), ("PerformanceCount", ctypes.c_uint64), ("ButtonChangeType", ctypes.c_int),
    ]  # fmt: skip


class _Contatto(ctypes.Structure):
    _fields_ = [
        ("pointerInfo", _Puntatore), ("touchFlags", wintypes.UINT), ("touchMask", wintypes.UINT),
        ("rcContact", wintypes.RECT), ("rcContactRaw", wintypes.RECT),
        ("orientation", wintypes.UINT), ("pressure", wintypes.UINT),
    ]  # fmt: skip


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.InitializeTouchInjection.argtypes = [wintypes.UINT, wintypes.DWORD]
_user32.InjectTouchInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Contatto)]
_avviato = False


def inietta(contatti: list[tuple[int, int, int, int]]) -> None:
    """Manda a Windows un istante con tutte le dita: (numero, segni, x, y) in pixel veri."""
    global _avviato
    with pixel_veri():
        if not _avviato:
            if not _user32.InitializeTouchInjection(DITA, 1):
                raise ctypes.WinError(ctypes.get_last_error())
            _avviato = True
        vettore = (_Contatto * len(contatti))()
        for voce, (numero, segni, x, y) in zip(vettore, contatti):
            voce.pointerInfo.pointerType = _TOCCO
            voce.pointerInfo.pointerId = numero
            voce.pointerInfo.pointerFlags = segni
            voce.pointerInfo.ptPixelLocation = wintypes.POINT(x, y)
        if not _user32.InjectTouchInput(len(vettore), vettore):
            raise ctypes.WinError(ctypes.get_last_error())
