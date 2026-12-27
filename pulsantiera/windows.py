"""Tastiera, mouse e finestre, con le API di Windows."""

import ctypes
import os
import subprocess
import time
from ctypes import wintypes

from .lingua import tr

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)


# Nelle due lingue: si sceglie quando si mostrano.
SENZA_PRIVILEGIO = (
    "privilegio basso: scorciatoie e finestre non funzioneranno. "
    "Avvia con: uv run --isolated python -m pulsantiera",
    "low privileges: shortcuts and windows will not work. "
    "Start with: uv run --isolated python -m pulsantiera",
)
AVVISO = (
    "Finestra di amministratore: Windows non accetta clic e tasti dal telefono",
    "Administrator window: Windows does not accept clicks and keys from the phone",
)


def privilegio_basso() -> bool:
    """Vero se Windows scarterà in silenzio l'input simulato (integrità bassa).

    Succede quando python.exe sta su un disco con quell'etichetta, come qui D:.
    """
    gruppi = subprocess.run(
        ["whoami", "/groups"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW
    ).stdout
    return b"S-1-16-4096" in gruppi


# --- Tastiera ---------------------------------------------------------------

TASTI_VIRTUALI = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "invio": 0x0D, "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "spazio": 0x20, "space": 0x20,
    "backspace": 0x08, "canc": 0x2E, "del": 0x2E, "ins": 0x2D, "stamp": 0x2C,
    "home": 0x24, "fine": 0x23, "end": 0x23, "pagsu": 0x21, "paggiu": 0x22,
    "sinistra": 0x25, "su": 0x26, "destra": 0x27, "giu": 0x28,
    "virgola": 0xBC, "punto": 0xBE,
    "muto": 0xAD, "volume_giu": 0xAE, "volume_su": 0xAF,
    "successivo": 0xB0, "precedente": 0xB1, "stop": 0xB2, "play": 0xB3,
    **{f"f{n}": 0x6F + n for n in range(1, 25)},
    **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
}  # fmt: skip

# Tasti "estesi": senza questo segno alcuni programmi li leggono dal tastierino numerico.
ESTESI = {0x5B, 0x2E, 0x2D, 0x2C, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28,
          0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3}  # fmt: skip

KEYEVENTF_EXTENDEDKEY = 0x1
KEYEVENTF_KEYUP = 0x2
KEYEVENTF_UNICODE = 0x4


class _Mouse(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t),
    ]  # fmt: skip


class _Tastiera(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t),
    ]  # fmt: skip


class _Unione(ctypes.Union):
    _fields_ = [("mi", _Mouse), ("ki", _Tastiera)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _Unione)]


user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT


def leggi_scorciatoia(testo: str) -> tuple[int, ...]:
    """Traduce "win+shift+s" nei codici dei tasti. ValueError se un nome non esiste."""
    codici = []
    for nome in testo.lower().split("+"):
        nome = nome.strip()
        if nome not in TASTI_VIRTUALI:
            raise ValueError(tr(f'tasto sconosciuto "{nome}" in "{testo}"', f'unknown key "{nome}" in "{testo}"'))
        codici.append(TASTI_VIRTUALI[nome])
    return tuple(codici)


def _invia(eventi: list[_Input]) -> None:
    vettore = (_Input * len(eventi))(*eventi)
    if user32.SendInput(len(eventi), vettore, ctypes.sizeof(_Input)) != len(eventi):
        raise OSError(tr("Windows ha rifiutato i tasti", "Windows refused the keys"))


def premi_scorciatoia(codici: tuple[int, ...]) -> None:
    def evento(codice: int, rilascio: bool) -> _Input:
        segni = KEYEVENTF_EXTENDEDKEY if codice in ESTESI else 0
        segni |= KEYEVENTF_KEYUP if rilascio else 0
        scansione = user32.MapVirtualKeyW(codice, 0)
        return _Input(1, _Unione(ki=_Tastiera(codice, scansione, segni, 0, 0)))

    _invia([evento(c, False) for c in codici] + [evento(c, True) for c in reversed(codici)])


def codici_tasto(nome: str) -> tuple[int, ...] | None:
    """Codici di un tasto con un nome ("invio") o di un carattere della tastiera italiana."""
    if nome in TASTI_VIRTUALI:
        return (TASTI_VIRTUALI[nome],)
    codice = user32.VkKeyScanW(nome) if len(nome) == 1 and ord(nome) < 0x10000 else -1
    if codice == -1:
        return None
    segni = codice >> 8  # 1 maiuscole, 2 ctrl, 4 alt
    prima = [v for bit, v in ((1, 0x10), (2, 0x11), (4, 0x12)) if segni & bit]
    return (*prima, codice & 0xFF)


def scrivi(testo: str) -> None:
    """Scrive il testo carattere per carattere, qualunque sia la tastiera impostata."""
    eventi = []
    for carattere in testo.replace("\r\n", "\n"):
        if carattere in "\n\t":
            tasto = 0x0D if carattere == "\n" else 0x09
            coppie = [(tasto, user32.MapVirtualKeyW(tasto, 0), 0)]
        else:
            dati = carattere.encode("utf-16-le", "ignore")
            coppie = [
                (0, int.from_bytes(dati[i : i + 2], "little"), KEYEVENTF_UNICODE)
                for i in range(0, len(dati), 2)
            ]
        for codice, scansione, segni in coppie:
            for rilascio in (0, KEYEVENTF_KEYUP):
                eventi.append(
                    _Input(1, _Unione(ki=_Tastiera(codice, scansione, segni | rilascio, 0, 0)))
                )
    if eventi:
        _invia(eventi)


# --- Mouse ------------------------------------------------------------------

TASTI_MOUSE = {"sinistro": (0x02, 0x04), "destro": (0x08, 0x10), "centrale": (0x20, 0x40)}
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000


def _mouse(segni: int, dx: int = 0, dy: int = 0, dati: int = 0) -> _Input:
    return _Input(0, _Unione(mi=_Mouse(dx, dy, dati & 0xFFFFFFFF, segni, 0, 0)))


def muovi_mouse(dx: int, dy: int) -> None:
    _invia([_mouse(MOUSEEVENTF_MOVE, dx, dy)])


def rotella(destra: int, su: int) -> None:
    """Uno scatto della rotella vale 120; i programmi moderni accettano anche le frazioni."""
    eventi = []
    if su:
        eventi.append(_mouse(MOUSEEVENTF_WHEEL, dati=su))
    if destra:
        eventi.append(_mouse(MOUSEEVENTF_HWHEEL, dati=destra))
    if eventi:
        _invia(eventi)


def tasto_mouse(nome: str, giu: bool) -> None:
    _invia([_mouse(TASTI_MOUSE[nome][0 if giu else 1])])


# --- Finestre ---------------------------------------------------------------

_Visita = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [_Visita, wintypes.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
for _nome in ("IsWindowVisible", "IsIconic", "GetWindowTextLengthW", "SetForegroundWindow"):
    getattr(user32, _nome).argtypes = [wintypes.HWND]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
user32.VkKeyScanW.restype = ctypes.c_short
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetForegroundWindow.restype = wintypes.HWND
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetCurrentProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
]  # fmt: skip

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x80
SW_RESTORE = 9
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def processo_di(finestra: int) -> str:
    """Nome dell'eseguibile che possiede la finestra, per esempio "Code.exe"."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(finestra, ctypes.byref(pid))
    processo = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not processo:
        return ""
    try:
        testo = ctypes.create_unicode_buffer(1024)
        lunghezza = wintypes.DWORD(len(testo))
        if not kernel32.QueryFullProcessImageNameW(processo, 0, testo, ctypes.byref(lunghezza)):
            return ""
        return os.path.basename(testo.value)
    finally:
        kernel32.CloseHandle(processo)


kernel32.GetApplicationUserModelId.argtypes = [
    wintypes.HANDLE, ctypes.POINTER(wintypes.UINT), wintypes.LPWSTR,
]  # fmt: skip


def app_dello_store(pid: int) -> str | None:
    """Identificativo dell'app ("5319275A.WhatsAppDesktop_...!App"), None per gli altri."""
    processo = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not processo:
        return None
    try:
        testo = ctypes.create_unicode_buffer(512)
        lunghezza = wintypes.UINT(len(testo))
        errore = kernel32.GetApplicationUserModelId(processo, ctypes.byref(lunghezza), testo)
        return None if errore else testo.value
    finally:
        kernel32.CloseHandle(processo)


# Finestre di explorer.exe che non sono cartelle: il desktop e la barra delle applicazioni.
CLASSI_ESCLUSE = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def _classe(finestra: int) -> str:
    testo = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(finestra, testo, len(testo))
    return testo.value


def titolo(finestra: int) -> str:
    testo = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(finestra, testo, len(testo))
    return testo.value


advapi32.OpenProcessToken.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
]  # fmt: skip
advapi32.GetTokenInformation.argtypes = [
    wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
]  # fmt: skip
TOKEN_QUERY = 0x8
TOKEN_ELEVATION = 20
ERROR_ACCESS_DENIED = 5


def _amministratore(processo: int) -> bool:
    chiave = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(processo, TOKEN_QUERY, ctypes.byref(chiave)):
        return ctypes.get_last_error() == ERROR_ACCESS_DENIED
    try:
        elevato, scritti = wintypes.DWORD(), wintypes.DWORD()
        advapi32.GetTokenInformation(
            chiave, TOKEN_ELEVATION, ctypes.byref(elevato), 4, ctypes.byref(scritti)
        )
        return bool(elevato.value)
    finally:
        kernel32.CloseHandle(chiave)


def finestra_protetta() -> bool:
    """Vero se davanti c'è un programma avviato come amministratore e questo non lo è."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    processo = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not processo:
        return False
    try:
        return _amministratore(processo) and not _amministratore(kernel32.GetCurrentProcess())
    finally:
        kernel32.CloseHandle(processo)


def finestre_di(processo: str) -> list[int]:
    """Le finestre di quel programma, dalla più recente."""
    trovate: list[int] = []

    @_Visita
    def visita(finestra, _):
        if (
            user32.IsWindowVisible(finestra)
            and user32.GetWindowTextLengthW(finestra)
            and not user32.GetWindowLongW(finestra, GWL_EXSTYLE) & WS_EX_TOOLWINDOW
            and processo_di(finestra).lower() == processo.lower()
            and _classe(finestra) not in CLASSI_ESCLUSE
        ):
            trovate.append(finestra)
        return True

    user32.EnumWindows(visita, 0)
    return trovate


def attendi_davanti(finestra: int, secondi: float = 1) -> None:
    """Aspetta che la finestra riceva davvero la tastiera, prima di mandarle dei tasti."""
    fine = time.monotonic() + secondi
    while user32.GetForegroundWindow() != finestra:
        if time.monotonic() > fine:
            raise OSError(tr("la finestra non è venuta davanti", "the window did not come to the front"))
        time.sleep(0.02)


def porta_davanti(finestra: int) -> None:
    if user32.IsIconic(finestra):
        user32.ShowWindow(finestra, SW_RESTORE)
    # Windows lascia cambiare finestra solo a chi ha generato l'ultimo input:
    # basta un movimento del mouse di zero pixel.
    _invia([_Input(0, _Unione(mi=_Mouse()))])
    user32.SetForegroundWindow(finestra)


def apri(programma: str, processo: str | None) -> None:
    finestre = finestre_di(processo) if processo else []
    if finestre:
        porta_davanti(finestre[0])
    else:
        os.startfile(programma, cwd=os.path.expanduser("~"))


def modifica_testo(percorso: str) -> None:
    os.startfile(percorso, "edit")
