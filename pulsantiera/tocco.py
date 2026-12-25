"""Le dita sul telefono diventano tocchi veri di Windows, anche più di uno insieme."""

import ctypes
from ctypes import wintypes

from .schermo_windows import pixel_veri

DITA = 10
SCALA = 65535  # il telefono manda le posizioni da 0 a SCALA, qualunque sia il monitor
GIU, MUOVE, SU, ANNULLA = range(4)

_IN_PORTATA, _A_CONTATTO = 0x2, 0x4
_PREMUTO = 0x10000 | _IN_PORTATA | _A_CONTATTO
_AGGIORNATO = 0x20000 | _IN_PORTATA | _A_CONTATTO
_ALZATO = 0x40000
_ANNULLATO = 0x40000 | 0x8000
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


class Tocco:
    """Uno per collegamento: ricorda le dita appoggiate, per poterle alzare tutte."""

    def __init__(self, riquadro: tuple[int, int, int, int], manda=inietta):
        self._x, self._y, self._larghezza, self._altezza = riquadro
        self._manda = manda
        self._giu: dict[int, tuple[int, int]] = {}

    def gestisci(self, dita) -> None:
        """Ogni voce è [numero, fase, x, y]. Quelle non valide non fanno nulla."""
        if not isinstance(dita, list):
            return
        premute, alzate = set(), {}
        for voce in dita[:DITA]:
            if not (isinstance(voce, list) and len(voce) == 4 and all(type(v) is int for v in voce)):
                continue
            numero, fase, x, y = voce
            if not (0 <= numero < DITA and 0 <= x <= SCALA and 0 <= y <= SCALA):
                continue
            punto = (
                self._x + x * (self._larghezza - 1) // SCALA,
                self._y + y * (self._altezza - 1) // SCALA,
            )
            if fase == GIU and numero not in self._giu:
                premute.add(numero)
            elif numero not in self._giu or fase not in (GIU, MUOVE, SU, ANNULLA):
                continue
            elif fase in (SU, ANNULLA):
                alzate[numero] = _ALZATO if fase == SU else _ANNULLATO
            self._giu[numero] = punto
        self._istante({numero: _PREMUTO for numero in premute})
        # Windows vuole il dito alzato nello stesso punto dell'ultimo aggiornamento, già mandato.
        if alzate:
            self._istante(alzate)
            for numero in alzate:
                self._giu.pop(numero, None)

    def mantieni(self) -> None:
        """Un dito fermo va ripetuto, o Windows lo considera sparito."""
        self._istante({})

    def rilascia(self) -> None:
        """Il telefono è sparito: nessun dito deve restare appoggiato."""
        if self._giu:
            self._istante({numero: _ANNULLATO for numero in self._giu})
            self._giu.clear()

    def _istante(self, segni: dict[int, int]) -> None:
        contatti = [(n, segni.get(n, _AGGIORNATO), *p) for n, p in sorted(self._giu.items())]
        if not contatti:
            return
        try:
            self._manda(contatti)
        except OSError:
            self._giu.clear()  # Windows ha perso il filo: si riparte dal prossimo tocco
            raise
