"""Temperature leggibili senza permessi di amministratore.

CPU da Core Temp (deve essere aperto), scheda video dal driver AMD, dischi da Windows.
La scheda madre e i dischi che rispondono solo agli amministratori restano fuori.
"""

import ctypes
import struct
from ctypes import wintypes
from typing import NamedTuple

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
_kernel32.OpenFileMappingW.restype = wintypes.HANDLE
_kernel32.MapViewOfFile.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t,
]  # fmt: skip
_kernel32.MapViewOfFile.restype = ctypes.c_void_p
_kernel32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
]  # fmt: skip
_kernel32.CreateFileW.restype = wintypes.HANDLE
_kernel32.DeviceIoControl.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
]  # fmt: skip


def scheda(nome, icona, gradi, dettaglio="", caldo=70, critico=85) -> dict:
    stato = "assente"
    if gradi is not None:
        stato = "critico" if gradi >= critico else "caldo" if gradi >= caldo else "normale"
        gradi = round(gradi)
    return {"nome": nome, "icona": icona, "gradi": gradi, "dettaglio": dettaglio, "stato": stato}


# --- CPU --------------------------------------------------------------------

FILE_MAP_READ = 4
MISURA_CORE_TEMP = 3208  # fino ai watt della prima CPU


def leggi_core_temp(dati: bytes) -> tuple[str, list[float]]:
    """Nome della CPU e gradi Celsius di ogni core, dalla memoria condivisa di Core Temp."""
    core, cpu = struct.unpack_from("<2I", dati, 1536)
    quanti = min(core * max(cpu, 1), 256)
    gradi = list(struct.unpack_from(f"<{quanti}f", dati, 1544))
    nome = dati[2584:2684].split(b"\0")[0].decode("ascii", "replace").strip()
    fahrenheit, distanza = dati[2684], dati[2685]
    if distanza:  # Core Temp può mostrare quanto manca al massimo, invece dei gradi
        massimi = struct.unpack_from("<128I", dati, 1024)
        gradi = [massimi[i // max(core, 1)] - g for i, g in enumerate(gradi)]
    if fahrenheit:
        gradi = [(g - 32) / 1.8 for g in gradi]
    return nome, gradi


def memoria_core_temp() -> bytes | None:
    """I dati che Core Temp condivide con gli altri programmi, None se è chiuso."""
    memoria = _kernel32.OpenFileMappingW(FILE_MAP_READ, False, "CoreTempMappingObjectEx")
    if not memoria:
        return None
    try:
        vista = _kernel32.MapViewOfFile(memoria, FILE_MAP_READ, 0, 0, 0)
        if not vista:
            return None
        dati = ctypes.string_at(vista, MISURA_CORE_TEMP)
        _kernel32.UnmapViewOfFile(vista)
        return dati
    finally:
        _kernel32.CloseHandle(memoria)


def _cpu() -> dict:
    dati = memoria_core_temp()
    if not dati:
        return scheda("CPU", "cpu", None, "apri Core Temp")
    nome, gradi = leggi_core_temp(dati)
    if not gradi:
        return scheda("CPU", "cpu", None, "Core Temp non risponde")
    return scheda("CPU", "cpu", max(gradi), nome or "core più caldo", 75, 90)


# --- Scheda video AMD -------------------------------------------------------

SENSORE_GPU, SENSORE_PUNTO_CALDO, CARICO_GPU, WATT_GPU = 8, 27, 19, 23


class LetturaAmd(NamedTuple):
    sensori: dict[int, int]
    usata: int  # memoria video, in MB
    totale: int


class _MemoriaAmd(ctypes.Structure):
    _fields_ = [
        ("misura", ctypes.c_longlong), ("tipo", ctypes.c_char * 256), ("banda", ctypes.c_longlong),
    ]  # fmt: skip


class _Amd:
    def __init__(self):
        self._adl = ctypes.WinDLL("atiadlxx.dll")
        self._blocchi = []

        @ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_int)
        def alloca(misura):
            self._blocchi.append(ctypes.create_string_buffer(misura))
            return ctypes.addressof(self._blocchi[-1])

        self._alloca = alloca  # il driver lo richiama: non va liberato
        self._contesto = ctypes.c_void_p()
        if self._adl.ADL2_Main_Control_Create(alloca, 1, ctypes.byref(self._contesto)):
            raise OSError("driver AMD non disponibile")
        quanti = ctypes.c_int()
        self._adl.ADL2_Adapter_NumberOfAdapters_Get(self._contesto, ctypes.byref(quanti))
        for self._adattatore in range(quanti.value):
            if self.sensori():
                memoria = _MemoriaAmd()
                self._adl.ADL2_Adapter_MemoryInfo_Get(
                    self._contesto, self._adattatore, ctypes.byref(memoria)
                )
                self._totale = memoria.misura // 2**20
                return
        raise OSError("nessun sensore AMD")

    def leggi(self) -> LetturaAmd:
        usata = ctypes.c_int()
        self._adl.ADL2_Adapter_VRAMUsage_Get(
            self._contesto, self._adattatore, ctypes.byref(usata)
        )
        return LetturaAmd(self.sensori(), usata.value, self._totale)

    def sensori(self) -> dict[int, int]:
        dati = (ctypes.c_int * 513)()  # misura, poi 256 coppie (presente, valore)
        if self._adl.ADL2_New_QueryPMLogData_Get(
            self._contesto, self._adattatore, ctypes.byref(dati)
        ):
            return {}
        return {s: dati[2 + 2 * s] for s in range(256) if dati[1 + 2 * s]}


_amd: _Amd | None = None


def leggi_amd() -> LetturaAmd | None:
    global _amd
    try:
        _amd = _amd or _Amd()
        return _amd.leggi()
    except OSError:
        return None


def _gpu() -> list[dict]:
    lettura = leggi_amd()
    if not lettura:
        return []
    media = lettura.sensori.get(SENSORE_GPU) or None
    caldo = lettura.sensori.get(SENSORE_PUNTO_CALDO) or None
    return [
        scheda("Scheda video", "gpu", media, "media", 80, 95),
        scheda("Scheda video", "gpu", caldo, "punto più caldo", 95, 105),
    ]


# --- Dischi -----------------------------------------------------------------

IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
DESCRIZIONE, PROTOCOLLO_ADATTATORE, TEMPERATURA = 0, 49, 52
BUS_NVME = 17


def _chiedi(disco, richiesta: bytes) -> bytes | None:
    risposta = ctypes.create_string_buffer(richiesta, max(len(richiesta), 1024))
    letti = wintypes.DWORD()
    riuscito = _kernel32.DeviceIoControl(
        disco, IOCTL_STORAGE_QUERY_PROPERTY, richiesta, len(richiesta),
        risposta, len(risposta), ctypes.byref(letti), None,
    )  # fmt: skip
    return risposta.raw[: letti.value] if riuscito else None


def _gradi_disco(disco, nvme: bool) -> int | None:
    dati = _chiedi(disco, struct.pack("<II4x", TEMPERATURA, 0))
    if dati and len(dati) >= 24:
        quanti = min(struct.unpack_from("<H", dati, 12)[0], (len(dati) - 24) // 16)
        gradi = [struct.unpack_from("<h", dati, 26 + 16 * i)[0] for i in range(quanti)]
        gradi = [g for g in gradi if 0 < g < 150]
        if gradi:
            return max(gradi)
    if nvme:  # alcuni dischi rispondono solo con la pagina "salute" del protocollo NVMe
        richiesta = struct.pack(
            "<II10I", PROTOCOLLO_ADATTATORE, 0, 3, 2, 2, 0, 40, 512, 0, 0, 0, 0
        )
        dati = _chiedi(disco, richiesta + bytes(512))
        if dati and len(dati) >= 51:
            gradi = struct.unpack_from("<H", dati, 49)[0] - 273
            if 0 < gradi < 150:
                return gradi
    return None


def _dischi() -> list[dict]:
    schede = []
    for numero in range(16):
        disco = _kernel32.CreateFileW(rf"\\.\PhysicalDrive{numero}", 0, 3, None, 3, 0, None)
        if disco == wintypes.HANDLE(-1).value:
            continue
        try:
            dati = _chiedi(disco, struct.pack("<II4x", DESCRIZIONE, 0))
            if not dati or len(dati) < 32:
                continue
            inizio = struct.unpack_from("<I", dati, 16)[0]
            nome = dati[inizio:].split(b"\0")[0].decode("ascii", "replace").strip()
            nvme = struct.unpack_from("<I", dati, 28)[0] == BUS_NVME
            gradi = _gradi_disco(disco, nvme)
        finally:
            _kernel32.CloseHandle(disco)
        limiti = (65, 80) if nvme else (48, 58)
        dettaglio = nome if gradi is not None else f"{nome.split()[0]}: serve amministratore"
        schede.append(scheda("SSD" if nvme else "Disco", "disco", gradi, dettaglio, *limiti))
    return schede


def leggi() -> list[dict]:
    return [_cpu(), *_gpu(), *_dischi()]
