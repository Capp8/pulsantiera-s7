"""Tastiera, mouse e programmi, con le API di macOS. Le stesse funzioni di windows.py."""

import ctypes
import os
import subprocess
import time

import Quartz
from AppKit import NSEvent, NSEventTypeSystemDefined
from ApplicationServices import (
    AXIsProcessTrusted,
    AXIsProcessTrustedWithOptions,
    kAXTrustedCheckOptionPrompt,
)

from .lingua import tr

PERMESSO = "Impostazioni di Sistema, Privacy e sicurezza, Accessibilità"
PERMESSO_EN = "System Settings, Privacy & Security, Accessibility"
# Nelle due lingue: si sceglie quando si mostrano.
SENZA_PRIVILEGIO = (
    f"mouse e tastiera non funzioneranno finché non dai il permesso in {PERMESSO}",
    f"mouse and keyboard will not work until you grant the permission in {PERMESSO_EN}",
)
AVVISO = (
    f"Il Mac non accetta clic e tasti: dai il permesso in {PERMESSO}",
    f"The Mac does not accept clicks and keys: grant the permission in {PERMESSO_EN}",
)


def privilegio_basso() -> bool:
    """Vero se macOS scarterà in silenzio l'input simulato. La prima volta chiede il permesso."""
    return not AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})


def finestra_protetta() -> bool:
    """Vero se clic e tasti non arrivano: qui dipende solo dal permesso, non dalla finestra."""
    return not AXIsProcessTrusted()


bloccato = finestra_protetta  # qui non c'è una finestra da togliere di mezzo


# --- Tastiera ---------------------------------------------------------------

COMANDO, MAIUSCOLE, OPZIONE, CONTROLLO = 0x37, 0x38, 0x3A, 0x3B
SEGNI = {
    COMANDO: Quartz.kCGEventFlagMaskCommand,
    MAIUSCOLE: Quartz.kCGEventFlagMaskShift,
    OPZIONE: Quartz.kCGEventFlagMaskAlternate,
    CONTROLLO: Quartz.kCGEventFlagMaskControl,
}
# Tasti multimediali: per macOS non sono tasti ma avvisi di sistema, qui distinti da questo numero.
MULTIMEDIALE = 0x1000

TASTI_VIRTUALI = {
    "ctrl": CONTROLLO, "shift": MAIUSCOLE, "alt": OPZIONE, "win": COMANDO, "cmd": COMANDO,
    "invio": 0x24, "enter": 0x24, "esc": 0x35, "tab": 0x30, "spazio": 0x31, "space": 0x31,
    "backspace": 0x33, "canc": 0x75, "del": 0x75, "ins": 0x72, "stamp": 0x69,
    "home": 0x73, "fine": 0x77, "end": 0x77, "pagsu": 0x74, "paggiu": 0x79,
    "sinistra": 0x7B, "su": 0x7E, "destra": 0x7C, "giu": 0x7D,
    "virgola": 0x2B, "punto": 0x2F,
    "volume_su": MULTIMEDIALE, "volume_giu": MULTIMEDIALE + 1, "muto": MULTIMEDIALE + 7,
    "play": MULTIMEDIALE + 16, "successivo": MULTIMEDIALE + 17, "precedente": MULTIMEDIALE + 18,
    **{f"f{n}": codice for n, codice in enumerate((
        0x7A, 0x78, 0x63, 0x76, 0x60, 0x61, 0x62, 0x64, 0x65, 0x6D,
        0x67, 0x6F, 0x69, 0x6B, 0x71, 0x6A, 0x40, 0x4F, 0x50, 0x5A,
    ), 1)},
    # Posizioni della tastiera americana, uguali su quella italiana; _disposizione() le corregge per le altre.
    **dict(zip("asdfhgzxcv", range(0x00, 0x0A))),
    **dict(zip("bqweryt123465", range(0x0B, 0x18))),
    "9": 0x19, "7": 0x1A, "8": 0x1C, "0": 0x1D, "o": 0x1F, "u": 0x20, "i": 0x22, "p": 0x23,
    "l": 0x25, "j": 0x26, "k": 0x28, "n": 0x2D, "m": 0x2E,
}  # fmt: skip


def _disposizione() -> dict[str, tuple[int, ...]]:
    """Carattere -> tasti che lo scrivono, con la tastiera impostata. Va chiamata nel thread principale."""
    carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    carbon.TISCopyCurrentKeyboardLayoutInputSource.restype = ctypes.c_void_p
    carbon.TISGetInputSourceProperty.restype = ctypes.c_void_p
    carbon.TISGetInputSourceProperty.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    cf.CFDataGetBytePtr.restype = ctypes.c_void_p
    cf.CFDataGetBytePtr.argtypes = [ctypes.c_void_p]
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    carbon.UCKeyTranslate.argtypes = [
        ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32), ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p,
    ]  # fmt: skip
    sorgente = carbon.TISCopyCurrentKeyboardLayoutInputSource()
    if not sorgente:
        return {}
    trovati: dict[str, tuple[int, ...]] = {}
    try:
        nome = ctypes.c_void_p.in_dll(carbon, "kTISPropertyUnicodeKeyLayoutData")
        dati = carbon.TISGetInputSourceProperty(sorgente, nome)
        if not dati:  # tastiere come quella cinese
            return {}
        tavola = cf.CFDataGetBytePtr(dati)
        tipo = carbon.LMGetKbdType()
        for segni, prima in ((0, ()), (2, (MAIUSCOLE,)), (8, (OPZIONE,)), (10, (MAIUSCOLE, OPZIONE))):
            for codice in range(0x33):
                morto, quanti, testo = ctypes.c_uint32(), ctypes.c_ulong(), (ctypes.c_uint16 * 4)()
                esito = carbon.UCKeyTranslate(
                    tavola, codice, 0, segni, tipo, 1, ctypes.byref(morto), 4, ctypes.byref(quanti), testo
                )
                if esito == 0 and quanti.value == 1 and testo[0] > 0x20:
                    trovati.setdefault(chr(testo[0]), (*prima, codice))
    finally:
        cf.CFRelease(sorgente)
    return trovati


# Letta una volta all'avvio, quando a importare è il thread principale: altrove macOS non lo permette.
_caratteri = _disposizione()
TASTI_VIRTUALI.update(
    {c: _caratteri[c][-1] for c in "abcdefghijklmnopqrstuvwxyz0123456789" if c in _caratteri}
)

# Una sorgente a parte: i tasti tenuti giù sulla tastiera vera non si mescolano a quelli del telefono.
_sorgente = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStatePrivate)
_MODIFICATORI = Quartz.kCGEventFlagMaskNonCoalesced
for _segno in SEGNI.values():
    _MODIFICATORI |= _segno


def leggi_scorciatoia(testo: str) -> tuple[int, ...]:
    """Traduce "cmd+shift+s" nei codici dei tasti. ValueError se un nome non esiste."""
    codici = []
    for nome in testo.lower().split("+"):
        nome = nome.strip()
        if nome not in TASTI_VIRTUALI:
            raise ValueError(tr(f'tasto sconosciuto "{nome}" in "{testo}"', f'unknown key "{nome}" in "{testo}"'))
        codici.append(TASTI_VIRTUALI[nome])
    return tuple(codici)


def _invia(evento) -> None:
    if evento is None:
        raise OSError(tr("macOS ha rifiutato i tasti", "macOS refused the keys"))
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, evento)


def evento_tasto(codice: int, giu: bool, segni: int):
    if codice >= MULTIMEDIALE:
        fase = 0xA if giu else 0xB
        return NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
            NSEventTypeSystemDefined, (0, 0), fase << 8, 0, 0, None, 8,
            (codice - MULTIMEDIALE) << 16 | fase << 8, -1,
        ).CGEvent()  # fmt: skip
    evento = Quartz.CGEventCreateKeyboardEvent(_sorgente, codice, giu)
    # macOS segna da sé le frecce e i tasti funzione: quel segno va conservato.
    Quartz.CGEventSetFlags(evento, Quartz.CGEventGetFlags(evento) & ~_MODIFICATORI | segni)
    return evento


def premi_scorciatoia(codici: tuple[int, ...]) -> None:
    segni = 0
    for codice in codici:
        segni |= SEGNI.get(codice, 0)
        _invia(evento_tasto(codice, True, segni))
    for codice in reversed(codici):
        segni &= ~SEGNI.get(codice, 0)
        _invia(evento_tasto(codice, False, segni))


def codici_tasto(nome: str) -> tuple[int, ...] | None:
    """Codici di un tasto con un nome ("invio") o di un carattere della tastiera impostata."""
    if nome in TASTI_VIRTUALI:
        return (TASTI_VIRTUALI[nome],)
    return _caratteri.get(nome)


PEZZO = 20  # oltre, macOS taglia il testo di un evento


def pezzi(testo: str) -> list[str]:
    """Il testo diviso in ciò che un evento può portare; a capo e tabulazioni restano da soli."""
    divisi, attuale, lungo = [], "", 0
    for carattere in testo.replace("\r\n", "\n").replace("\r", "\n"):
        misura = 2 if ord(carattere) > 0xFFFF else 1
        if carattere in "\n\t" or lungo + misura > PEZZO:
            divisi += [attuale] if attuale else []
            attuale, lungo = "", 0
        if carattere in "\n\t":
            divisi.append(carattere)
        else:
            attuale, lungo = attuale + carattere, lungo + misura
    return divisi + ([attuale] if attuale else [])


def scrivi(testo: str) -> None:
    """Scrive il testo, qualunque sia la tastiera impostata."""
    for pezzo in pezzi(testo):
        codice = {"\n": 0x24, "\t": 0x30}.get(pezzo)
        for giu in (True, False):
            evento = evento_tasto(codice or 0, giu, 0)
            if codice is None:
                Quartz.CGEventKeyboardSetUnicodeString(evento, len(pezzo.encode("utf-16-le")) // 2, pezzo)
            _invia(evento)


# --- Mouse ------------------------------------------------------------------

# Nome -> numero per macOS, evento quando si preme, quando si lascia e quando si trascina.
TASTI_MOUSE = {
    "sinistro": (0, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp, Quartz.kCGEventLeftMouseDragged),
    "destro": (1, Quartz.kCGEventRightMouseDown, Quartz.kCGEventRightMouseUp, Quartz.kCGEventRightMouseDragged),
    "centrale": (2, Quartz.kCGEventOtherMouseDown, Quartz.kCGEventOtherMouseUp, Quartz.kCGEventOtherMouseDragged),
}
VICINO = 5  # punti fra due clic che valgono ancora come doppio
PUNTI_ROTELLA = 100 / 120  # uno scatto di rotella vale 120, e una pagina scorre di circa 100 punti

_premuti: list[str] = []
_punto = (0.0, 0.0)  # dove abbiamo messo il cursore, e quando
_messo = float("-inf")
_clic = ("", 0.0, (0.0, 0.0), 0)  # ultimo tasto, quando, dove, quanti di fila
_resto = [0.0, 0.0]


def schermi() -> list[tuple[int, tuple[int, int, int, int]]]:
    """Numero e (x, y, larghezza, altezza) in punti di ogni monitor, prima il principale."""
    _, numeri, _ = Quartz.CGGetActiveDisplayList(16, None, None)
    trovati = []
    for numero in numeri:
        r = Quartz.CGDisplayBounds(numero)
        trovati.append((numero, (int(r.origin.x), int(r.origin.y), int(r.size.width), int(r.size.height))))
    return sorted(trovati, key=lambda s: s[0] != Quartz.CGMainDisplayID())


def _dove() -> tuple[float, float]:
    # Un movimento appena mandato non si vede subito: rileggendo si perderebbe.
    if time.monotonic() - _messo < 0.1:
        return _punto
    p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    return p.x, p.y


def entro(prima: tuple[float, float], dopo: tuple[float, float], riquadri: list) -> tuple[float, float]:
    """Il punto d'arrivo, fermato al bordo del monitor di partenza se cadrebbe fuori da tutti."""

    def dentro(p, r) -> bool:
        return r[0] <= p[0] < r[0] + r[2] and r[1] <= p[1] < r[1] + r[3]

    if not riquadri or any(dentro(dopo, r) for r in riquadri):
        return dopo
    x, y, larghezza, altezza = next((r for r in riquadri if dentro(prima, r)), riquadri[0])
    return min(max(dopo[0], x), x + larghezza - 1), min(max(dopo[1], y), y + altezza - 1)


def muovi_a(x: float, y: float) -> None:
    global _punto, _messo
    prima = _dove()
    numero, *_, trascina = TASTI_MOUSE[_premuti[0]] if _premuti else (0, Quartz.kCGEventMouseMoved)
    evento = Quartz.CGEventCreateMouseEvent(None, trascina, (x, y), numero)
    Quartz.CGEventSetIntegerValueField(evento, Quartz.kCGMouseEventDeltaX, round(x - prima[0]))
    Quartz.CGEventSetIntegerValueField(evento, Quartz.kCGMouseEventDeltaY, round(y - prima[1]))
    _invia(evento)
    _punto, _messo = (x, y), time.monotonic()


def muovi_mouse(dx: int, dy: int) -> None:
    x, y = _dove()
    muovi_a(*entro((x, y), (x + dx, y + dy), [r for _, r in schermi()]))


def scorri(destra: float, su: float) -> None:
    """Scorre di tanti punti. I decimali si tengono per la volta dopo."""
    _resto[0] += destra
    _resto[1] += su
    x, y = int(_resto[0]), int(_resto[1])
    if x or y:
        _resto[0] -= x
        _resto[1] -= y
        # Per macOS i valori positivi vanno verso l'alto e verso sinistra.
        _invia(Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitPixel, 2, y, -x))


def rotella(destra: int, su: int) -> None:
    scorri(destra * PUNTI_ROTELLA, su * PUNTI_ROTELLA)


def tasto_mouse(nome: str, giu: bool) -> None:
    """Preme o lascia un tasto. Su macOS è chi manda i clic a dire se sono doppi."""
    global _clic
    numero, preme, lascia, _ = TASTI_MOUSE[nome]
    punto, ora = _dove(), time.monotonic()
    if giu:
        ultimo, quando, dove, quanti = _clic
        di_fila = (
            nome == ultimo
            and ora - quando < NSEvent.doubleClickInterval()
            and max(abs(punto[0] - dove[0]), abs(punto[1] - dove[1])) <= VICINO
        )
        _clic = (nome, ora, punto, quanti + 1 if di_fila else 1)
        if nome not in _premuti:
            _premuti.append(nome)
    elif nome in _premuti:
        _premuti.remove(nome)
    evento = Quartz.CGEventCreateMouseEvent(None, preme if giu else lascia, punto, numero)
    Quartz.CGEventSetIntegerValueField(evento, Quartz.kCGMouseEventClickState, _clic[3])
    _invia(evento)


# --- Programmi --------------------------------------------------------------


def _open(*argomenti: str) -> None:
    subprocess.run(["/usr/bin/open", *argomenti], check=True, capture_output=True, timeout=30)


def apri(programma: str, processo: str | None) -> None:
    """Apre un programma, dal nome o dal percorso. Se è già aperto macOS lo porta davanti da sé."""
    percorso = os.path.expanduser(programma)
    if os.path.exists(percorso):
        _open(os.path.abspath(percorso))
    else:
        _open("-a", programma)


def modifica_testo(percorso: str) -> None:
    _open("-t", percorso)


def apri_indirizzo(indirizzo: str, programma: str | None = None) -> None:
    """Apre un sito già controllato da siti.normalizza, nel browser predefinito o in quello indicato."""
    _open(*(["-b", programma] if programma else []), indirizzo)
