"""I monitor di Windows: dove stanno e come si fotografano."""

import ctypes
from contextlib import contextmanager
from ctypes import wintypes

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

_PER_MONITOR = ctypes.c_void_p(-4)
_PRINCIPALE = 1
_COPIA = 0x00CC0020
_CURSORE_VISIBILE = 1
_NORMALE = 3


class _Monitor(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32),
    ]  # fmt: skip


class _Intestazione(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]  # fmt: skip


class _Cursore(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
        ("hCursor", wintypes.HANDLE), ("ptScreenPos", wintypes.POINT),
    ]  # fmt: skip


class _Icona(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HANDLE), ("hbmColor", wintypes.HANDLE),
    ]  # fmt: skip


_Visita = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.c_void_p, wintypes.LPARAM)


def _firma(funzione, risultato, *argomenti) -> None:
    funzione.restype, funzione.argtypes = risultato, argomenti


_firma(_user32.SetThreadDpiAwarenessContext, ctypes.c_void_p, ctypes.c_void_p)
_firma(_user32.EnumDisplayMonitors, wintypes.BOOL, wintypes.HDC, ctypes.c_void_p, _Visita, wintypes.LPARAM)
_firma(_user32.GetMonitorInfoW, wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(_Monitor))
_firma(_user32.GetDC, wintypes.HDC, wintypes.HWND)
_firma(_user32.ReleaseDC, ctypes.c_int, wintypes.HWND, wintypes.HDC)
_firma(_user32.GetCursorInfo, wintypes.BOOL, ctypes.POINTER(_Cursore))
_firma(_user32.GetIconInfo, wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(_Icona))
_firma(
    _user32.DrawIconEx, wintypes.BOOL, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HANDLE,
    ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.HANDLE, wintypes.UINT,
)  # fmt: skip
_firma(_gdi32.CreateCompatibleDC, wintypes.HDC, wintypes.HDC)
_firma(
    _gdi32.CreateDIBSection, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(_Intestazione), wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
)  # fmt: skip
_firma(_gdi32.SelectObject, wintypes.HANDLE, wintypes.HDC, wintypes.HANDLE)
_firma(
    _gdi32.BitBlt, wintypes.BOOL, wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
)  # fmt: skip
_firma(_gdi32.DeleteObject, wintypes.BOOL, wintypes.HANDLE)
_firma(_gdi32.DeleteDC, wintypes.BOOL, wintypes.HDC)


@contextmanager
def pixel_veri():
    """Le coordinate di Windows senza l'ingrandimento dello schermo, solo per questo thread."""
    prima = _user32.SetThreadDpiAwarenessContext(_PER_MONITOR)
    try:
        yield
    finally:
        _user32.SetThreadDpiAwarenessContext(prima)


def monitor_collegati() -> dict[str, tuple[int, int, int, int]]:
    """Nome e (x, y, larghezza, altezza) di ogni monitor, con lati pari: prima il principale, poi gli
    altri nell'ordine di Windows."""
    trovati = []

    @_Visita
    def visita(monitor, _dc, _riquadro, _dati):
        info = _Monitor(ctypes.sizeof(_Monitor))
        if _user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            r = info.rcMonitor
            numero = int("".join(filter(str.isdigit, info.szDevice)) or 0)  # "DISPLAY2" -> 2
            riquadro = (r.left, r.top, (r.right - r.left) & ~1, (r.bottom - r.top) & ~1)
            trovati.append((not info.dwFlags & _PRINCIPALE, numero, info.szDevice, riquadro))
        return True

    with pixel_veri():
        _user32.EnumDisplayMonitors(None, None, visita, 0)
    return {nome: riquadro for *_, nome, riquadro in sorted(trovati)}


class Foto:
    """Fotografa un rettangolo dello schermo, con il cursore, sempre nella stessa memoria."""

    def __init__(self, riquadro: tuple[int, int, int, int]):
        self.x, self.y, self.larghezza, self.altezza = riquadro
        self.misura = self.larghezza * self.altezza * 4
        with pixel_veri():
            self._schermo = _user32.GetDC(None)
            self._memoria = _gdi32.CreateCompatibleDC(self._schermo)
            forma = _Intestazione(
                ctypes.sizeof(_Intestazione), self.larghezza, -self.altezza, 1, 32  # negativo: righe dall'alto
            )
            dati = ctypes.c_void_p()
            self._bitmap = _gdi32.CreateDIBSection(self._schermo, forma, 0, ctypes.byref(dati), None, 0)
        if not self._bitmap:
            raise OSError("Windows non ha dato la memoria per fotografare lo schermo")
        _gdi32.SelectObject(self._memoria, self._bitmap)
        self.indirizzo = dati.value

    def scatta(self) -> bytes:
        with pixel_veri():
            if not _gdi32.BitBlt(
                self._memoria, 0, 0, self.larghezza, self.altezza, self._schermo, self.x, self.y, _COPIA
            ):
                raise OSError("Windows non lascia fotografare lo schermo (bloccato?)")
            self._disegna_cursore()
        _gdi32.GdiFlush()
        return ctypes.string_at(self.indirizzo, self.misura)

    def _disegna_cursore(self) -> None:
        cursore = _Cursore(ctypes.sizeof(_Cursore))
        if not _user32.GetCursorInfo(ctypes.byref(cursore)) or not cursore.flags & _CURSORE_VISIBILE:
            return
        icona = _Icona()
        if not _user32.GetIconInfo(cursore.hCursor, ctypes.byref(icona)):
            return
        x = cursore.ptScreenPos.x - self.x - icona.xHotspot
        y = cursore.ptScreenPos.y - self.y - icona.yHotspot
        _user32.DrawIconEx(self._memoria, x, y, cursore.hCursor, 0, 0, 0, None, _NORMALE)
        for bitmap in (icona.hbmMask, icona.hbmColor):
            if bitmap:
                _gdi32.DeleteObject(bitmap)

    def chiudi(self) -> None:
        _gdi32.DeleteObject(self._bitmap)
        _gdi32.DeleteDC(self._memoria)
        _user32.ReleaseDC(None, self._schermo)
