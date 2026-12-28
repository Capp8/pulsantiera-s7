"""Legge e controlla config.yaml."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import interruttori, sistema, siti
from .azioni import Tasto
from .lingua import LINGUE, tr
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
    lingua: str | None = None  # None: il telefono la chiede
    chiudi_popup: str | None = None  # attività pianificata di Windows che chiude i popup invadenti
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
    _esigi(isinstance(dati, list), tr(f'{dove}: "tasti" deve essere un elenco', f'{dove}: "tasti" must be a list'))
    _esigi(len(dati) <= MASSIMO_TASTI, tr(f"{dove}: al massimo {MASSIMO_TASTI} tasti", f"{dove}: {MASSIMO_TASTI} buttons at most"))
    return tuple(_tasto(t, dove, in_cartella) for t in dati)


def _tasto(dati, dove: str, in_cartella: bool = False) -> Tasto:
    _esigi(isinstance(dati, dict), tr(f"{dove}: atteso un tasto con id, nome e azione", f"{dove}: expected a button with id, nome and an action"))
    id_ = dati.get("id")
    _esigi(
        isinstance(id_, str) and re.fullmatch(r"[A-Za-z0-9_-]+", id_),
        tr(f"{dove}: id mancante o non valido (solo lettere, numeri, - e _)", f"{dove}: missing or invalid id (letters, numbers, - and _ only)"),
    )
    dove = tr(f'{dove}, tasto "{id_}"', f'{dove}, button "{id_}"')

    ignoti = dati.keys() - CAMPI
    _esigi(not ignoti, tr(f"{dove}: campo sconosciuto {', '.join(map(str, ignoti))}", f"{dove}: unknown field {', '.join(map(str, ignoti))}"))
    if "tasti" in dati:
        return _cartella(dati, dove, in_cartella)
    presenti = [a for a in AZIONI if a in dati]
    _esigi(len(presenti) == 1, tr(f"{dove}: serve una sola azione fra {', '.join(AZIONI)}", f"{dove}: exactly one action is needed among {', '.join(AZIONI)}"))
    for campo in ("nome", "icona", "cartella", "processo", *AZIONI):
        if campo in dati:
            _esigi(
                isinstance(dati[campo], str) and dati[campo].strip(),
                tr(f'{dove}: "{campo}" deve essere un testo', f'{dove}: "{campo}" must be text'),
            )
    for campo, azione in SOLO_CON.items():
        _esigi(campo not in dati or azione in dati, tr(f'{dove}: "{campo}" vale solo con {azione}', f'{dove}: "{campo}" only works with {azione}'))
    timeout = dati.get("timeout", 120)
    _esigi(
        type(timeout) in (int, float) and timeout > 0,
        tr(f'{dove}: "timeout" deve essere un numero di secondi', f'{dove}: "timeout" must be a number of seconds'),
    )
    mostra = dati.get("mostra_esito", False)
    _esigi(isinstance(mostra, bool), tr(f'{dove}: "mostra_esito" deve essere true o false', f'{dove}: "mostra_esito" must be true or false'))
    icona = dati.get("icona")
    _esigi(
        icona is None or icona in ICONE,
        tr(f'{dove}: icona sconosciuta "{icona}" (ci sono: {", ".join(sorted(ICONE))})', f'{dove}: unknown icon "{icona}" (available: {", ".join(sorted(ICONE))})'),
    )
    if "interruttore" in dati:
        nome = dati["interruttore"]
        _esigi(
            nome in interruttori.NOMI,
            tr(f'{dove}: interruttore sconosciuto "{nome}" (ci sono: {", ".join(interruttori.NOMI)})', f'{dove}: unknown switch "{nome}" (available: {", ".join(interruttori.NOMI)})'),
        )
        icona = icona or nome
    if "sistema" in dati:
        nome = dati["sistema"]
        _esigi(
            nome in sistema.AZIONI,
            tr(f'{dove}: azione di sistema sconosciuta "{nome}" (ci sono: {", ".join(sistema.AZIONI)})', f'{dove}: unknown system action "{nome}" (available: {", ".join(sistema.AZIONI)})'),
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
    _esigi(not in_cartella, tr(f"{dove}: una cartella non può stare dentro un'altra", f"{dove}: a folder cannot go inside another one"))
    ignoti = dati.keys() - {"id", "nome", "icona", "tasti"}
    _esigi(not ignoti, tr(f"{dove}: una cartella non ha {', '.join(map(str, ignoti))}", f"{dove}: a folder does not have {', '.join(map(str, ignoti))}"))
    nome, icona = dati.get("nome", dati["id"]), dati.get("icona", "cartella")
    _esigi(isinstance(nome, str) and nome.strip(), tr(f'{dove}: "nome" deve essere un testo', f'{dove}: "nome" must be text'))
    _esigi(isinstance(icona, str) and icona in ICONE, tr(f'{dove}: icona sconosciuta "{icona}"', f'{dove}: unknown icon "{icona}"'))
    tasti = _elenco(dati["tasti"] or [], dove, True)
    return Tasto(id=dati["id"], nome=nome, icona=icona, tasti=tasti)


def _pagina(id_, dati) -> Pagina:
    dove = tr(f'pagina "{id_}"', f'page "{id_}"')
    _esigi(isinstance(dati, dict), tr(f"{dove}: attesi nome e tasti", f"{dove}: expected nome and tasti"))
    ignoti = dati.keys() - {"nome", "tipo", "icona", "tasti", "quando_attivo"}
    _esigi(not ignoti, tr(f"{dove}: campo sconosciuto {', '.join(map(str, ignoti))}", f"{dove}: unknown field {', '.join(map(str, ignoti))}"))
    tipo = dati.get("tipo", "tasti")
    _esigi(isinstance(tipo, str) and tipo in TIPI, tr(f'{dove}: tipo sconosciuto "{tipo}" (ci sono: {", ".join(TIPI)})', f'{dove}: unknown type "{tipo}" (available: {", ".join(TIPI)})'))
    if tipo == "tasti":
        tasti = dati.get("tasti")
        _esigi(isinstance(tasti, list) and tasti, tr(f"{dove}: nessun tasto", f"{dove}: no buttons"))
    else:
        _esigi("tasti" not in dati, tr(f'{dove}: una pagina "{tipo}" non ha tasti', f'{dove}: a "{tipo}" page has no buttons'))
        tasti = []
    attivo = dati.get("quando_attivo", [])
    _esigi(
        isinstance(attivo, list) and all(isinstance(a, str) for a in attivo),
        tr(f'{dove}: "quando_attivo" deve essere un elenco di programmi', f'{dove}: "quando_attivo" must be a list of programs'),
    )
    icona = dati.get("icona", TIPI[tipo])
    _esigi(isinstance(icona, str) and icona in ICONE, tr(f'{dove}: icona sconosciuta "{icona}"', f'{dove}: unknown icon "{icona}"'))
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
    _esigi(isinstance(pagine, dict) and pagine, tr('manca l\'elenco "pagine"', 'the "pagine" list is missing'))

    ignoti = dati.keys() - {"pagine", "wifi", "schermi_pc", "lingua", "chiudi_popup"}
    _esigi(not ignoti, tr(f"campo sconosciuto {', '.join(map(str, ignoti))}", f"unknown field {', '.join(map(str, ignoti))}"))
    wifi = dati.get("wifi", False)
    _esigi(isinstance(wifi, bool), tr('"wifi" deve essere true o false', '"wifi" must be true or false'))
    schermi_pc = dati.get("schermi_pc", True)
    _esigi(isinstance(schermi_pc, bool), tr('"schermi_pc" deve essere true o false', '"schermi_pc" must be true or false'))
    scelta = dati.get("lingua")
    _esigi(scelta is None or scelta in LINGUE, tr('"lingua" deve essere it o en', '"lingua" must be it or en'))

    popup = dati.get("chiudi_popup")
    _esigi(
        popup is None or isinstance(popup, str) and re.fullmatch(r"[\w][\w .-]*", popup),
        tr('"chiudi_popup" deve essere il nome di un\'attività pianificata', '"chiudi_popup" must be the name of a scheduled task'),
    )

    config = Config(tuple(_pagina(id_, p) for id_, p in pagine.items()), wifi, schermi_pc, scelta, popup)
    visti = set()
    for tasto in (t for p in config.pagine for t in tutti(p.tasti)):
        _esigi(tasto.id not in visti, tr(f'id "{tasto.id}" usato due volte', f'id "{tasto.id}" used twice'))
        visti.add(tasto.id)
    return config
