"""Comprime in H.264 con i componenti di Windows (Media Foundation), senza librerie in più.

Le foto dello schermo sono BGRA: il convertitore di Windows le porta in NV12 e il codificatore
Microsoft, in modalità a bassa latenza, restituisce un fotogramma per ogni fotogramma.
Va creato e usato sempre nello stesso thread.
"""

import ctypes
import uuid
from ctypes import wintypes

_ole32 = ctypes.WinDLL("ole32")
_mfplat = ctypes.WinDLL("mfplat")


class _Guid(ctypes.Structure):
    _fields_ = [("byte", ctypes.c_ubyte * 16)]

    def __init__(self, testo: str):
        super().__init__((ctypes.c_ubyte * 16)(*uuid.UUID(testo).bytes_le))


class _Variante(ctypes.Structure):
    _fields_ = [
        ("tipo", wintypes.WORD), ("riservati", wintypes.WORD * 3),
        ("valore", ctypes.c_uint64), ("resto", ctypes.c_uint64),
    ]  # fmt: skip


class _InfoUscita(ctypes.Structure):
    _fields_ = [("segni", wintypes.DWORD), ("misura", wintypes.DWORD), ("allineamento", wintypes.DWORD)]


class _DatiUscita(ctypes.Structure):
    _fields_ = [
        ("flusso", wintypes.DWORD), ("campione", ctypes.c_void_p),
        ("stato", wintypes.DWORD), ("eventi", ctypes.c_void_p),
    ]  # fmt: skip


def _video(codice: bytes | int) -> _Guid:
    numero = codice if isinstance(codice, int) else int.from_bytes(codice, "little")
    return _Guid(f"{numero:08x}-0000-0010-8000-00aa00389b71")


CONVERTITORE = _Guid("98230571-0087-4204-b020-3282538e57d3")
CODIFICATORE = _Guid("6ca50344-051a-4ded-9779-a43305165e35")
IID_TRASFORMAZIONE = _Guid("bf94c121-5b05-4e6f-8000-ba598961414d")
IID_CODEC = _Guid("901db4c7-31ce-41a2-85dc-8fa0bf41b8da")

VIDEO = _video(b"vids")
H264, NV12, RGB32 = _video(b"H264"), _video(b"NV12"), _video(22)

TIPO_PRINCIPALE = _Guid("48eba18e-f8c9-4687-bf11-0a74c9f96a8f")
SOTTOTIPO = _Guid("f7e34c9a-42e8-4714-b74b-cb29d72c35e5")
MISURA = _Guid("1652c33d-d6b2-4012-b834-72030849a37d")
FOTOGRAMMI = _Guid("c459a2e8-3d2c-4e44-b132-fee5156c7bb0")
PROPORZIONE = _Guid("c6376a1e-8d0a-4027-be45-6d9a0ad39bb6")
INTRECCIO = _Guid("e2724bb8-e676-4806-b4b2-a8d6efb44ccd")
BITRATE = _Guid("20332624-fb0d-4d9e-bd0d-cbf6786c102e")
PROFILO = _Guid("ad76a80b-2d5c-4e0b-b375-64e520137036")
PASSO_RIGA = _Guid("644b4e48-1e02-4516-b0eb-c01ca9d49ac6")
BASSA_LATENZA = _Guid("9c27891a-ed7a-40e1-88e8-b22727a024ee")
DISTANZA_CHIAVE = _Guid("95f31b26-95a4-41aa-9303-246a7fc6eef1")

PROGRESSIVO, PROFILO_BASE = 2, 66
INIZIA, NUOVO_FLUSSO = 0x10000000, 0x10000003
SERVE_ALTRO = 0xC00D6D72
VT_BOOL, VT_UI4 = 11, 19

_PGUID = ctypes.POINTER(_Guid)
_PVOID = ctypes.POINTER(ctypes.c_void_p)
_PDWORD = ctypes.POINTER(wintypes.DWORD)


def _controlla(esito: int) -> None:
    if esito < 0:
        raise OSError(f"codificatore video: errore 0x{esito & 0xFFFFFFFF:08X}")


class _Com:
    """Un oggetto COM: i suoi metodi si chiamano per posizione nella tabella."""

    def __init__(self, puntatore: ctypes.c_void_p):
        self.p = puntatore

    def esito(self, posizione: int, tipi: tuple = (), *valori) -> int:
        tabella = ctypes.cast(self.p, ctypes.POINTER(_PVOID)).contents
        funzione = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *tipi)(tabella[posizione])
        return funzione(self.p, *valori)

    def __call__(self, posizione: int, tipi: tuple = (), *valori) -> None:
        _controlla(self.esito(posizione, tipi, *valori))

    def rilascia(self) -> None:
        if self.p:
            self.esito(2)
            self.p = None


def _nuovo(funzione, *prima) -> _Com:
    puntatore = ctypes.c_void_p()
    _controlla(funzione(*prima, ctypes.byref(puntatore)))
    return _Com(puntatore)


def _trasformazione(classe: _Guid) -> _Com:
    return _nuovo(_ole32.CoCreateInstance, ctypes.byref(classe), None, 1, ctypes.byref(IID_TRASFORMAZIONE))


def _tipo(sottotipo: _Guid, larghezza: int, altezza: int, fps: int, altri=()) -> _Com:
    tipo = _nuovo(_mfplat.MFCreateMediaType)
    for chiave, valore in ((TIPO_PRINCIPALE, VIDEO), (SOTTOTIPO, sottotipo)):
        tipo(24, (_PGUID, _PGUID), chiave, valore)  # SetGUID
    for chiave, alto, basso in ((MISURA, larghezza, altezza), (FOTOGRAMMI, fps, 1), (PROPORZIONE, 1, 1)):
        tipo(22, (_PGUID, ctypes.c_uint64), chiave, alto << 32 | basso)  # SetUINT64
    for chiave, valore in ((INTRECCIO, PROGRESSIVO), *altri):
        tipo(21, (_PGUID, wintypes.DWORD), chiave, valore)  # SetUINT32
    return tipo


def _campione(capienza: int) -> tuple[_Com, _Com]:
    """Un campione con la sua memoria."""
    campione = _nuovo(_mfplat.MFCreateSample)
    memoria = _nuovo(_mfplat.MFCreateMemoryBuffer, capienza)
    campione(42, (ctypes.c_void_p,), memoria.p)  # AddBuffer
    return campione, memoria


def _leggi(campione: _Com) -> bytes:
    memoria = _nuovo(lambda dove: campione.esito(41, (_PVOID,), dove))  # ConvertToContiguousBuffer
    dati, quanti = ctypes.c_void_p(), wintypes.DWORD()
    memoria(3, (_PVOID, _PDWORD, _PDWORD), ctypes.byref(dati), None, ctypes.byref(quanti))
    letti = ctypes.string_at(dati, quanti.value)
    memoria(4)
    memoria.rilascia()
    return letti


class Codificatore:
    def __init__(self, larghezza: int, altezza: int, fps: int = 30, bit_al_secondo: int = 8_000_000):
        _controlla(_ole32.CoInitializeEx(None, 0))
        _controlla(_mfplat.MFStartup(0x20070, 0))
        self._misura = larghezza * altezza * 4
        self._durata = 10_000_000 // fps
        self._tempo = 0

        self._converte = _trasformazione(CONVERTITORE)
        # Il passo positivo dice che la prima riga è quella in alto.
        rgb = _tipo(RGB32, larghezza, altezza, fps, ((PASSO_RIGA, larghezza * 4),))
        nv12 = _tipo(NV12, larghezza, altezza, fps)
        self._imposta(self._converte, 15, rgb)
        self._imposta(self._converte, 16, nv12)

        self._comprime = _trasformazione(CODIFICATORE)
        opzioni = _nuovo(lambda dove: self._comprime.esito(0, (_PGUID, _PVOID), IID_CODEC, dove))
        for chiave, genere, valore in ((BASSA_LATENZA, VT_BOOL, 0xFFFF), (DISTANZA_CHIAVE, VT_UI4, fps * 10)):
            opzioni(9, (_PGUID, ctypes.POINTER(_Variante)), chiave, _Variante(genere, (0, 0, 0), valore, 0))
        opzioni.rilascia()
        uscita = _tipo(H264, larghezza, altezza, fps, ((BITRATE, bit_al_secondo), (PROFILO, PROFILO_BASE)))
        entrata = _tipo(NV12, larghezza, altezza, fps)
        self._imposta(self._comprime, 16, uscita)
        self._imposta(self._comprime, 15, entrata)

        self._capienze = {}
        for trasformazione in (self._converte, self._comprime):
            info = _InfoUscita()
            trasformazione(7, (wintypes.DWORD, ctypes.POINTER(_InfoUscita)), 0, ctypes.byref(info))
            self._capienze[trasformazione] = max(info.misura, larghezza * altezza * 3 // 2)
            for messaggio in (INIZIA, NUOVO_FLUSSO):
                trasformazione(23, (ctypes.c_int, ctypes.c_size_t), messaggio, 0)

    @staticmethod
    def _imposta(trasformazione: _Com, posizione: int, tipo: _Com) -> None:
        """SetInputType (15) o SetOutputType (16)."""
        trasformazione(posizione, (wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD), 0, tipo.p, 0)
        tipo.rilascia()

    def _entra(self, trasformazione: _Com, campione: _Com) -> None:
        campione(36, (ctypes.c_int64,), self._tempo)  # SetSampleTime
        campione(38, (ctypes.c_int64,), self._durata)
        trasformazione(24, (wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD), 0, campione.p, 0)

    def _esce(self, trasformazione: _Com) -> _Com | None:
        campione, memoria = _campione(self._capienze[trasformazione])
        memoria.rilascia()
        dati, stato = _DatiUscita(0, campione.p, 0, None), wintypes.DWORD()
        esito = trasformazione.esito(
            25,
            (wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(_DatiUscita), _PDWORD),
            0, 1, ctypes.byref(dati), ctypes.byref(stato),
        )  # fmt: skip
        if dati.eventi:
            _Com(ctypes.c_void_p(dati.eventi)).rilascia()
        if esito & 0xFFFFFFFF == SERVE_ALTRO:
            campione.rilascia()
            return None
        _controlla(esito)
        return campione

    def comprimi(self, indirizzo: int) -> bytes:
        """Comprime la foto BGRA (righe dall'alto) che sta a quell'indirizzo di memoria."""
        foto, memoria = _campione(self._misura)
        dove = ctypes.c_void_p()
        memoria(3, (_PVOID, _PDWORD, _PDWORD), ctypes.byref(dove), None, None)  # Lock
        ctypes.memmove(dove, indirizzo, self._misura)
        memoria(4)  # Unlock
        memoria(6, (wintypes.DWORD,), self._misura)  # SetCurrentLength
        memoria.rilascia()

        self._entra(self._converte, foto)
        convertita = self._esce(self._converte)
        foto.rilascia()
        self._entra(self._comprime, convertita)
        convertita.rilascia()
        self._tempo += self._durata
        pezzi = []
        while pronto := self._esce(self._comprime):
            pezzi.append(_leggi(pronto))
            pronto.rilascia()
        return b"".join(pezzi)

    def chiudi(self) -> None:
        self._converte.rilascia()
        self._comprime.rilascia()
        _mfplat.MFShutdown()
        _ole32.CoUninitialize()
