"""Le icone e i nomi dei programmi, come li mostra Windows."""

import ctypes
import shutil
from ctypes import POINTER, wintypes
from pathlib import Path

from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
from PIL import Image

SIIGBF_BIGGERSIZEOK = 0x1
SIIGBF_ICONONLY = 0x4


class IShellItemImageFactory(IUnknown):
    _iid_ = GUID("{bcc18b79-ba16-442f-80c4-8a59c30c463b}")
    _methods_ = [
        COMMETHOD(
            [], HRESULT, "GetImage",
            (["in"], wintypes.SIZE, "dimensione"),
            (["in"], ctypes.c_int, "opzioni"),
            (["out"], POINTER(wintypes.HBITMAP), "immagine"),
        ),
    ]  # fmt: skip


class IShellItem(IUnknown):
    _iid_ = GUID("{43826d1e-e718-42ee-bc55-a1e261c37bfe}")
    _methods_ = [
        COMMETHOD([], HRESULT, "BindToHandler"),  # non usati, ma l'ordine conta
        COMMETHOD([], HRESULT, "GetParent"),
        COMMETHOD(
            [], HRESULT, "GetDisplayName",
            (["in"], ctypes.c_int, "tipo"), (["out"], POINTER(ctypes.c_void_p), "nome"),
        ),
    ]  # fmt: skip


class _Intestazione(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]  # fmt: skip


class _Bitmap(ctypes.Structure):
    _fields_ = [
        ("bmType", wintypes.LONG), ("bmWidth", wintypes.LONG), ("bmHeight", wintypes.LONG),
        ("bmWidthBytes", wintypes.LONG), ("bmPlanes", wintypes.WORD),
        ("bmBitsPixel", wintypes.WORD), ("bmBits", ctypes.c_void_p),
    ]  # fmt: skip


_shell32 = ctypes.WinDLL("shell32")
_shell32.SHCreateItemFromParsingName.argtypes = [
    wintypes.LPCWSTR, ctypes.c_void_p, POINTER(GUID), ctypes.c_void_p,
]  # fmt: skip
_shell32.SHCreateItemFromParsingName.restype = HRESULT
_user32 = ctypes.WinDLL("user32")
_user32.GetDC.argtypes = [wintypes.HWND]
_user32.GetDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_gdi32 = ctypes.WinDLL("gdi32")
_gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
_gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
_gdi32.GetDIBits.argtypes = [
    wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT,
]  # fmt: skip


def immagine(programma: str) -> Image.Image:
    """L'icona di "C:/.../app.exe" o di "shell:AppsFolder\\...". Va chiamata nel thread COM."""
    percorso = programma
    if not programma.lower().startswith("shell:"):
        percorso = str(Path(shutil.which(programma) or programma).resolve())
    fabbrica = POINTER(IShellItemImageFactory)()
    _shell32.SHCreateItemFromParsingName(
        percorso, None, ctypes.byref(IShellItemImageFactory._iid_), ctypes.byref(fabbrica)
    )
    bitmap = fabbrica.GetImage(wintypes.SIZE(256, 256), SIIGBF_ICONONLY | SIIGBF_BIGGERSIZEOK)
    try:
        info = _Bitmap()
        _gdi32.GetObjectW(bitmap, ctypes.sizeof(info), ctypes.byref(info))
        larga, alta = info.bmWidth, abs(info.bmHeight)
        testa = _Intestazione(ctypes.sizeof(_Intestazione), larga, -alta, 1, 32)
        punti = ctypes.create_string_buffer(larga * alta * 4)
        dc = _user32.GetDC(None)
        righe = _gdi32.GetDIBits(dc, bitmap, 0, alta, punti, ctypes.byref(testa), 0)
        _user32.ReleaseDC(None, dc)
        if righe != alta:
            raise OSError("icona illeggibile")
    finally:
        _gdi32.DeleteObject(bitmap)
    return Image.frombuffer("RGBA", (larga, alta), punti.raw, "raw", "BGRa", 0, 1)


def nome_qui(programma: str) -> str:
    """Nome mostrato da Windows per un'app dello Store. Va chiamata nel thread COM."""
    elemento = POINTER(IShellItem)()
    _shell32.SHCreateItemFromParsingName(
        programma, None, ctypes.byref(IShellItem._iid_), ctypes.byref(elemento)
    )
    testo = elemento.GetDisplayName(0)
    try:
        return ctypes.wstring_at(testo)
    finally:
        ctypes.WinDLL("ole32").CoTaskMemFree(ctypes.c_void_p(testo))
