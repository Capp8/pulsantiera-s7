"""Sensori del Mac leggibili senza permessi di amministratore, attraverso IOKit.

Apple non li documenta: i nomi sono quelli usati dai programmi di monitoraggio. Ciò che un
modello non ha resta vuoto, il resto funziona lo stesso.
"""

import ctypes
import struct
from functools import cache

import objc
from Foundation import NSBundle

_TEMPERATURA = 15
_SENSORI_APPLE = {"PrimaryUsagePage": 0xFF00, "PrimaryUsage": 5}

_creato = {"retval": {"already_cfretained": True}}
_io: dict = {}
objc.loadBundleFunctions(
    NSBundle.bundleWithPath_("/System/Library/Frameworks/IOKit.framework"),
    _io,
    [
        ("IOHIDEventSystemClientCreate", b"@@", "", _creato),
        ("IOHIDEventSystemClientSetMatching", b"i@@"),
        ("IOHIDEventSystemClientCopyServices", b"@@", "", _creato),
        ("IOHIDServiceClientCopyProperty", b"@@@", "", _creato),
        ("IOHIDServiceClientCopyEvent", b"@@qiq", "", _creato),
        ("IOHIDEventGetFloatValue", b"d@i"),
        ("IOServiceMatching", b"@*", "", _creato),
        ("IORegistryEntryCreateCFProperty", b"@I@@I", "", _creato),
    ],
)
_iokit = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
_iokit.IOServiceMatching.restype = ctypes.c_void_p
_iokit.IOServiceGetMatchingService.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
_iokit.IOServiceGetMatchingService.restype = ctypes.c_uint32
_iokit.IOServiceOpen.argtypes = [
    ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32),
]  # fmt: skip
_iokit.IOConnectCallStructMethod.argtypes = [
    ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
]  # fmt: skip


def _servizio(nome: str) -> int:
    return _iokit.IOServiceGetMatchingService(0, _iokit.IOServiceMatching(nome.encode()))


@cache
def _sensori() -> list[tuple[str, object]]:
    """I termometri dei Mac con processore Apple. Restano gli stessi finché il Mac è acceso."""
    cliente = _io["IOHIDEventSystemClientCreate"](None)
    _io["IOHIDEventSystemClientSetMatching"](cliente, _SENSORI_APPLE)
    trovati = _io["IOHIDEventSystemClientCopyServices"](cliente) or []
    _sensori.cliente = cliente  # senza di lui i termometri smettono di rispondere
    return [(str(_io["IOHIDServiceClientCopyProperty"](s, "Product") or ""), s) for s in trovati]


def gradi() -> dict[str, float]:
    """Nome del termometro -> gradi. Se più termometri hanno lo stesso nome vale il più caldo."""
    letti: dict[str, float] = {}
    for nome, servizio in _sensori():
        evento = _io["IOHIDServiceClientCopyEvent"](servizio, _TEMPERATURA, 0, 0)
        if evento is not None:
            valore = _io["IOHIDEventGetFloatValue"](evento, _TEMPERATURA << 16)
            if 0 < valore < 150:
                letti[nome] = max(valore, letti.get(nome, 0))
    return letti


# --- SMC: il chip che misura consumi e, nei Mac Intel, temperature ------------

_LEGGI, _DESCRIVI = 5, 9
_FORMA = "<I6x18xIIBxxxBBBxI32s"  # SMCParamStruct: chiave, misura e tipo, esito, comando, dati


@cache
def _smc() -> int | None:
    collegamento = ctypes.c_uint32()
    servizio = _servizio("AppleSMC")
    compito = ctypes.c_uint32.in_dll(ctypes.CDLL(None), "mach_task_self_").value
    if not servizio or _iokit.IOServiceOpen(servizio, compito, 0, ctypes.byref(collegamento)):
        return None
    return collegamento.value


def _chiedi(chiave: int, comando: int, misura: int = 0) -> tuple | None:
    domanda = struct.pack(_FORMA, chiave, misura, 0, 0, 0, 0, comando, 0, b"")
    risposta = ctypes.create_string_buffer(len(domanda))
    lunga = ctypes.c_size_t(len(domanda))
    if _iokit.IOConnectCallStructMethod(_smc(), 2, domanda, len(domanda), risposta, ctypes.byref(lunga)):
        return None
    campi = struct.unpack(_FORMA, risposta.raw)
    return None if campi[4] else campi  # campi[4]: esito, zero se la chiave c'è


def smc(nome: str) -> float | None:
    """Il valore di una chiave SMC ("PSTR", "TC0P"), None se questo Mac non ce l'ha."""
    if _smc() is None:
        return None
    chiave = int.from_bytes(nome.encode(), "big")
    descrizione = _chiedi(chiave, _DESCRIVI)
    if not descrizione:
        return None
    misura, tipo = descrizione[1], descrizione[2].to_bytes(4, "big")
    letto = _chiedi(chiave, _LEGGI, misura)
    return numero(tipo, letto[-1][:misura]) if letto else None


def numero(tipo: bytes, dati: bytes) -> float | None:
    if tipo == b"flt " and len(dati) == 4:
        return struct.unpack("<f", dati)[0]
    if tipo[:2] == b"sp" and len(dati) == 2:  # "sp78": con segno, 8 bit dopo la virgola
        return int.from_bytes(dati, "big", signed=True) / 2 ** int(tipo[3:4], 16)
    return None


def carico_gpu() -> int | None:
    """Percentuale di lavoro della scheda grafica."""
    scheda = _servizio("IOAccelerator")
    if not scheda:
        return None
    try:
        misure = _io["IORegistryEntryCreateCFProperty"](scheda, "PerformanceStatistics", None, 0)
    finally:
        _iokit.IOObjectRelease(scheda)
    valore = (misure or {}).get("Device Utilization %")
    return None if valore is None else int(valore)
