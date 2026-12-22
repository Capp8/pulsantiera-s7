"""Loghi delle applicazioni, presi dai programmi installati sul PC."""

import ctypes
import hashlib
import io
import logging
import secrets
import shutil
from ctypes import POINTER, wintypes
from pathlib import Path

from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
from PIL import Image

from .com import nel_thread_com

log = logging.getLogger("uvicorn.error")

LATO = 144  # 48 px sulla pagina, per uno schermo a densità 3-4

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

# Le chiavi sono imprevedibili: un altro sito non può scoprire quali app hai.
_sale = secrets.token_bytes(16)
_png: dict[str, bytes] = {}
_chiavi: dict[str, str | None] = {}
_prenotati: dict[str, str] = {}  # chiave -> programma, per gli elenchi lunghi


def _immagine(percorso: str) -> Image.Image:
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


def _chiave(programma: str) -> str:
    return hashlib.sha256(_sale + programma.encode()).hexdigest()[:32]


def prenota(programma: str) -> str:
    """Chiave di un logo che sarà estratto solo quando il telefono lo chiede."""
    chiave = _chiave(programma)
    _prenotati[chiave] = programma
    return chiave


def logo_qui(programma: str) -> str | None:
    """Chiave del logo di un programma ("C:/.../app.exe" o "shell:AppsFolder\\..."), o None.

    Va chiamata nel thread COM; da fuori si usa logo().
    """
    if programma in _chiavi:
        return _chiavi[programma]
    chiave = None
    try:
        percorso = programma
        if not programma.lower().startswith("shell:"):
            percorso = str(Path(shutil.which(programma) or programma).resolve())
        immagine = _immagine(percorso)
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


def aggiungi(nome: str, dati: bytes) -> str:
    """Registra un logo già pronto (quelli dei siti) e ne restituisce la chiave."""
    chiave = _chiave(nome)
    _png[chiave] = dati
    return chiave


def png(chiave: str) -> bytes | None:
    if chiave not in _png and chiave in _prenotati:
        logo(_prenotati[chiave])
    return _png.get(chiave)
