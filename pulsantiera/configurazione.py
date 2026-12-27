"""Legge e controlla config.yaml."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import interruttori, sistema, siti
from .azioni import Tasto
from .piattaforma import scrivania

MASSIMO_TASTI = 24  # oltre gli 8 visibili la pagina scorre in verticale
AZIONI = ("comando", "scorciatoia", "programma", "interruttore", "sistema", "sito")
CAMPI = {"id", "nome", "icona", "mostra_esito", "cartella", "timeout", "processo", "tasti", *AZIONI}
# Tipo di pagina -> icona nella barra, se la pagina non ne sceglie un'altra.
TIPI = {
    "tasti": "griglia",
    "trackpad": "mouse",
    "tastiera": "tastiera",
    "schede": "schede",
    "volumi": "audio",
    "temperature": "indicatori",
    "claude": "chat",
    "impostazioni": "impostazioni",
}
# I disegni sono in pagina/icone.js. Senza icona, un programma o un sito mostra il suo logo.
ICONE = {
    "telecamera", "microfono", "audio", "play", "annulla", "taglia", "copia", "incolla",
    "cattura", "blocca", "terminale", "test", "controllo", "pacchetto", "internet",
    "attivita", "avvia", "cpu", "gpu", "disco", "telefono", "griglia", "casa", "strumenti",
    "mouse", "tastiera", "schede", "ram", "indicatori", "impostazioni", "spegni", "riavvia",
    "sospendi", "schermo", "duplica", "schermo_aggiunto", "cartella", "precedente", "successivo", "volume_giu", "volume_su",
    "ripeti", "salva", "cerca", "stampa", "note", "cuore", "stella", "video", "musica", "foto",
    "finestra", "chiudi", "posta", "calendario", "chat", "codice", "gioco", "lavoro",
}  # fmt: skip
SOLO_CON = {"cartella": "comando", "timeout": "comando", "processo": "programma"}


class ErroreConfig(Exception):
    pass


@dataclass(frozen=True)
class Pagina:
    id: str
    nome: str
    tasti: tuple[Tasto, ...] = ()
    quando_attivo: tuple[str, ...] = ()
    tipo: str = "tasti"
    icona: str = "griglia"


@dataclass(frozen=True)
class Config:
    pagine: tuple[Pagina, ...]
    wifi: bool = False
    schermi_pc: bool = True
    tasti: dict[str, Tasto] = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "tasti", {t.id: t for p in self.pagine for t in tutti(p.tasti)})


def tutti(tasti: tuple[Tasto, ...]) -> Iterator[Tasto]:
    """I tasti, compresi quelli dentro le cartelle."""
    for tasto in tasti:
        yield tasto
        yield from tasto.tasti or ()


def _esigi(condizione, messaggio: str) -> None:
    if not condizione:
        raise ErroreConfig(messaggio)


def _elenco(dati, dove: str, in_cartella: bool) -> tuple[Tasto, ...]:
    _esigi(isinstance(dati, list), f'{dove}: "tasti" deve essere un elenco')
    _esigi(len(dati) <= MASSIMO_TASTI, f"{dove}: al massimo {MASSIMO_TASTI} tasti")
    return tuple(_tasto(t, dove, in_cartella) for t in dati)


def _tasto(dati, dove: str, in_cartella: bool = False) -> Tasto:
    _esigi(isinstance(dati, dict), f"{dove}: atteso un tasto con id, nome e azione")
    id_ = dati.get("id")
    _esigi(
        isinstance(id_, str) and re.fullmatch(r"[A-Za-z0-9_-]+", id_),
        f"{dove}: id mancante o non valido (solo lettere, numeri, - e _)",
    )
    dove = f'{dove}, tasto "{id_}"'

    ignoti = dati.keys() - CAMPI
    _esigi(not ignoti, f"{dove}: campo sconosciuto {', '.join(map(str, ignoti))}")
    if "tasti" in dati:
        return _cartella(dati, dove, in_cartella)
    presenti = [a for a in AZIONI if a in dati]
    _esigi(len(presenti) == 1, f"{dove}: serve una sola azione fra {', '.join(AZIONI)}")
    for campo in ("nome", "icona", "cartella", "processo", *AZIONI):
        if campo in dati:
            _esigi(
                isinstance(dati[campo], str) and dati[campo].strip(),
                f'{dove}: "{campo}" deve essere un testo',
            )
    for campo, azione in SOLO_CON.items():
        _esigi(campo not in dati or azione in dati, f'{dove}: "{campo}" vale solo con {azione}')
    timeout = dati.get("timeout", 120)
    _esigi(
        type(timeout) in (int, float) and timeout > 0,
        f'{dove}: "timeout" deve essere un numero di secondi',
    )
    mostra = dati.get("mostra_esito", False)
    _esigi(isinstance(mostra, bool), f'{dove}: "mostra_esito" deve essere true o false')
    icona = dati.get("icona")
    _esigi(
        icona is None or icona in ICONE,
        f'{dove}: icona sconosciuta "{icona}" (ci sono: {", ".join(sorted(ICONE))})',
    )
    if "interruttore" in dati:
        nome = dati["interruttore"]
        _esigi(
            nome in interruttori.NOMI,
            f'{dove}: interruttore sconosciuto "{nome}" (ci sono: {", ".join(interruttori.NOMI)})',
        )
        icona = icona or nome
    if "sistema" in dati:
        nome = dati["sistema"]
        _esigi(
            nome in sistema.AZIONI,
            f'{dove}: azione di sistema sconosciuta "{nome}" (ci sono: {", ".join(sistema.AZIONI)})',
        )
        icona = icona or nome
    if "scorciatoia" in dati or "sito" in dati:
        try:
            if "sito" in dati:
                siti.normalizza(dati["sito"])
            else:
                scrivania.leggi_scorciatoia(dati["scorciatoia"])
        except ValueError as errore:
            raise ErroreConfig(f"{dove}: {errore}") from None

    return Tasto(
        id=id_,
        nome=dati.get("nome", id_),
        comando=dati.get("comando"),
        cartella=dati.get("cartella"),
        timeout=timeout,
        scorciatoia=dati.get("scorciatoia"),
        programma=dati.get("programma"),
        processo=dati.get("processo"),
        interruttore=dati.get("interruttore"),
        sistema=dati.get("sistema"),
        sito=siti.normalizza(dati["sito"]) if "sito" in dati else None,
        icona=icona or (None if "programma" in dati or "sito" in dati else "avvia"),
        mostra_esito=mostra,
    )


def _cartella(dati: dict, dove: str, in_cartella: bool) -> Tasto:
    _esigi(not in_cartella, f"{dove}: una cartella non può stare dentro un'altra")
    ignoti = dati.keys() - {"id", "nome", "icona", "tasti"}
    _esigi(not ignoti, f"{dove}: una cartella non ha {', '.join(map(str, ignoti))}")
    nome, icona = dati.get("nome", dati["id"]), dati.get("icona", "cartella")
    _esigi(isinstance(nome, str) and nome.strip(), f'{dove}: "nome" deve essere un testo')
    _esigi(isinstance(icona, str) and icona in ICONE, f'{dove}: icona sconosciuta "{icona}"')
    tasti = _elenco(dati["tasti"] or [], dove, True)
    return Tasto(id=dati["id"], nome=nome, icona=icona, tasti=tasti)


def _pagina(id_, dati) -> Pagina:
    dove = f'pagina "{id_}"'
    _esigi(isinstance(dati, dict), f"{dove}: attesi nome e tasti")
    ignoti = dati.keys() - {"nome", "tipo", "icona", "tasti", "quando_attivo"}
    _esigi(not ignoti, f"{dove}: campo sconosciuto {', '.join(map(str, ignoti))}")
    tipo = dati.get("tipo", "tasti")
    _esigi(isinstance(tipo, str) and tipo in TIPI, f'{dove}: tipo sconosciuto "{tipo}" (ci sono: {", ".join(TIPI)})')
    if tipo == "tasti":
        tasti = dati.get("tasti")
        _esigi(isinstance(tasti, list) and tasti, f"{dove}: nessun tasto")
    else:
        _esigi("tasti" not in dati, f'{dove}: una pagina "{tipo}" non ha tasti')
        tasti = []
    attivo = dati.get("quando_attivo", [])
    _esigi(
        isinstance(attivo, list) and all(isinstance(a, str) for a in attivo),
        f'{dove}: "quando_attivo" deve essere un elenco di programmi',
    )
    icona = dati.get("icona", TIPI[tipo])
    _esigi(isinstance(icona, str) and icona in ICONE, f'{dove}: icona sconosciuta "{icona}"')
    return Pagina(
        id=str(id_),
        nome=str(dati.get("nome", id_)),
        tasti=_elenco(tasti, dove, False),
        quando_attivo=tuple(attivo),
        tipo=tipo,
        icona=icona,
    )


def carica(percorso: Path) -> Config:
    try:
        return da_testo(percorso.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as errore:
        raise ErroreConfig(str(errore)) from None


def da_testo(testo: str) -> Config:
    try:
        dati = yaml.safe_load(testo)
    except yaml.YAMLError as errore:
        raise ErroreConfig(str(errore)) from None
    pagine = dati.get("pagine") if isinstance(dati, dict) else None
    _esigi(isinstance(pagine, dict) and pagine, 'manca l\'elenco "pagine"')

    ignoti = dati.keys() - {"pagine", "wifi", "schermi_pc"}
    _esigi(not ignoti, f"campo sconosciuto {', '.join(map(str, ignoti))}")
    wifi = dati.get("wifi", False)
    _esigi(isinstance(wifi, bool), '"wifi" deve essere true o false')
    schermi_pc = dati.get("schermi_pc", True)
    _esigi(isinstance(schermi_pc, bool), '"schermi_pc" deve essere true o false')

    config = Config(tuple(_pagina(id_, p) for id_, p in pagine.items()), wifi, schermi_pc)
    visti = set()
    for tasto in (t for p in config.pagine for t in tutti(p.tasti)):
        _esigi(tasto.id not in visti, f'id "{tasto.id}" usato due volte')
        visti.add(tasto.id)
    return config
