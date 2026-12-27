"""Modifiche a config.yaml fatte dal telefono: ordine delle pagine e dei tasti, tasti nuovi e cartelle.

Il telefono sceglie fra i programmi installati, le azioni di PRONTE, le scorciatoie da
tastiera e i siti da aprire in Chrome. I comandi liberi si scrivono solo sul PC. I commenti del file restano al loro posto.
"""

import io
import os
import re
import unicodedata
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

from . import MAC, siti
from .configurazione import Config, ErroreConfig, da_testo
from .lingua import LINGUE, tr

PRONTE = {
    "play": {"nome": "Play / Pausa", "icona": "play", "scorciatoia": "play"},
    "precedente": {"nome": "Precedente", "icona": "precedente", "scorciatoia": "precedente"},
    "successivo": {"nome": "Successivo", "icona": "successivo", "scorciatoia": "successivo"},
    "volume_giu": {"nome": "Volume -", "icona": "volume_giu", "scorciatoia": "volume_giu"},
    "volume_su": {"nome": "Volume +", "icona": "volume_su", "scorciatoia": "volume_su"},
    "audio": {"nome": "Audio", "interruttore": "audio"},
    "microfono": {"nome": "Microfono", "interruttore": "microfono"},
    "telecamera": {"nome": "Telecamera", "interruttore": "telecamera"},
    "annulla": {"nome": "Annulla", "icona": "annulla", "scorciatoia": "ctrl+z"},
    "ripeti": {"nome": "Ripeti", "icona": "ripeti", "scorciatoia": "ctrl+y"},
    "taglia": {"nome": "Taglia", "icona": "taglia", "scorciatoia": "ctrl+x"},
    "copia": {"nome": "Copia", "icona": "copia", "scorciatoia": "ctrl+c"},
    "incolla": {"nome": "Incolla", "icona": "incolla", "scorciatoia": "ctrl+v"},
    "seleziona": {"nome": "Seleziona tutto", "icona": "controllo", "scorciatoia": "ctrl+a"},
    "salva": {"nome": "Salva", "icona": "salva", "scorciatoia": "ctrl+s"},
    "trova": {"nome": "Trova", "icona": "cerca", "scorciatoia": "ctrl+f"},
    "stampa": {"nome": "Stampa", "icona": "stampa", "scorciatoia": "ctrl+p"},
    "appunti": {"nome": "Appunti", "icona": "note", "scorciatoia": "win+v"},
    "emoji": {"nome": "Emoji", "icona": "cuore", "scorciatoia": "win+punto"},
    "cattura": {"nome": "Cattura", "icona": "cattura", "scorciatoia": "win+shift+s"},
    "registra": {"nome": "Registra schermo", "icona": "video", "scorciatoia": "win+alt+r"},
    "desktop": {"nome": "Mostra desktop", "icona": "schermo", "scorciatoia": "win+d"},
    "finestre": {"nome": "Tutte le finestre", "icona": "finestra", "scorciatoia": "win+tab"},
    "cambia": {"nome": "Cambia finestra", "icona": "schede", "scorciatoia": "alt+tab"},
    "chiudi": {"nome": "Chiudi finestra", "icona": "chiudi", "scorciatoia": "alt+f4"},
    "intero": {"nome": "Schermo intero", "icona": "cattura", "scorciatoia": "f11"},
    "proietta": {"nome": "Proietta", "icona": "schermo", "scorciatoia": "win+p"},
    "impostazioni": {"nome": "Impostazioni PC", "icona": "impostazioni", "scorciatoia": "win+i"},
    "attivita": {"nome": "Gestione attività", "icona": "attivita", "scorciatoia": "ctrl+shift+esc"},
    "blocca": {
        "nome": "Blocca PC", "icona": "blocca",
        "comando": "rundll32.exe user32.dll,LockWorkStation",
    },
    "schermo": {"nome": "Spegni monitor", "sistema": "schermo"},
    "sospendi": {"nome": "Sospendi", "sistema": "sospendi"},
    "riavvia": {"nome": "Riavvia", "sistema": "riavvia"},
    "spegni": {"nome": "Spegni PC", "sistema": "spegni"},
}  # fmt: skip

# Sul Mac cambiano i tasti, e alcune azioni di Windows non ci sono.
PRONTE_MAC = {
    "annulla": {"scorciatoia": "cmd+z"},
    "ripeti": {"scorciatoia": "cmd+shift+z"},
    "taglia": {"scorciatoia": "cmd+x"},
    "copia": {"scorciatoia": "cmd+c"},
    "incolla": {"scorciatoia": "cmd+v"},
    "seleziona": {"scorciatoia": "cmd+a"},
    "salva": {"scorciatoia": "cmd+s"},
    "trova": {"scorciatoia": "cmd+f"},
    "stampa": {"scorciatoia": "cmd+p"},
    "emoji": {"scorciatoia": "ctrl+cmd+spazio"},
    "cattura": {"scorciatoia": "cmd+shift+5"},
    "desktop": {"scorciatoia": "f11"},
    "finestre": {"scorciatoia": "ctrl+su"},
    "cambia": {"nome": "Cambia programma", "scorciatoia": "cmd+tab"},
    "chiudi": {"scorciatoia": "cmd+w"},
    "intero": {"scorciatoia": "ctrl+cmd+f"},
    "impostazioni": {
        "nome": "Impostazioni Mac", "icona": "impostazioni",
        "programma": "/System/Applications/System Settings.app",
    },
    "attivita": {
        "nome": "Monitoraggio Attività", "icona": "attivita",
        "programma": "/System/Applications/Utilities/Activity Monitor.app",
    },
    "blocca": {"nome": "Blocca Mac", "icona": "blocca", "scorciatoia": "ctrl+cmd+q"},
    "spegni": {"nome": "Spegni Mac"},
}  # fmt: skip
SOLO_WINDOWS = {"telecamera", "appunti", "registra", "proietta"}


def per_mac(pronte: dict[str, dict]) -> dict[str, dict]:
    adatte = {}
    for id_, pronta in pronte.items():
        if id_ not in SOLO_WINDOWS:
            sua = PRONTE_MAC.get(id_, {})
            # Un programma prende il posto della scorciatoia o del comando di Windows.
            adatte[id_] = sua if "icona" in sua else pronta | sua
    return adatte


if MAC:
    PRONTE = per_mac(PRONTE)


def solo_presenti(testo: str, presente) -> str:
    """Il file di esempio senza i tasti dei programmi che questo computer non ha."""

    def scegli(tasto: re.Match) -> str:
        programma = re.search(r"^ +programma: (.+)$", tasto[0], re.M)
        return tasto[0] if not programma or presente(programma[1]) else ""

    return re.sub(r"^ +- id: .*\n(?: +[^\s-].*\n)*", scegli, testo, flags=re.M)


def _yaml() -> YAML:
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def _nome(richiesta: dict, predefinito: str = "") -> str:
    nome = richiesta.get("nome", predefinito)
    nome = " ".join(nome.split()) if isinstance(nome, str) else ""
    if not 0 < len(nome) <= 40:
        raise ErroreConfig(tr("Scrivi un nome, al massimo 40 caratteri", "Type a name, 40 characters at most"))
    return nome


def _tutti(dati) -> list[tuple[CommentedSeq, int]]:
    """Ogni tasto come (elenco che lo contiene, posizione), cartelle comprese."""
    posti = []
    for pagina in dati["pagine"].values():
        elenco = pagina.get("tasti") or []
        for i, tasto in enumerate(elenco):
            posti.append((elenco, i))
            posti.extend((tasto["tasti"], j) for j in range(len(tasto.get("tasti") or [])))
    return posti


def _trova(dati, id_) -> tuple[CommentedSeq, int]:
    for elenco, i in _tutti(dati):
        if elenco[i]["id"] == id_:
            return elenco, i
    raise ErroreConfig(tr("Quel pulsante non c'è più", "That button is no longer there"))


def _contenitore(dati, richiesta: dict) -> CommentedSeq:
    """L'elenco di tasti di una cartella o, senza "cartella", di una pagina."""
    if richiesta.get("cartella") is not None:
        elenco, i = _trova(dati, richiesta["cartella"])
        cartella = elenco[i]
        if "tasti" not in cartella:
            raise ErroreConfig(tr("Quella non è una cartella", "That is not a folder"))
        if cartella["tasti"] is None:
            cartella["tasti"] = CommentedSeq()
        return cartella["tasti"]
    pagina = dati["pagine"].get(richiesta.get("pagina"))
    if pagina is None or "tasti" not in pagina:
        raise ErroreConfig(tr("Quella pagina non contiene pulsanti", "That page has no buttons"))
    return pagina["tasti"]


def _ordina(dati, richiesta: dict, _) -> None:
    elenco, ids = _contenitore(dati, richiesta), richiesta.get("ids")
    per_id = {t["id"]: t for t in elenco}
    if not isinstance(ids, list) or sorted(map(str, ids)) != sorted(per_id):
        raise ErroreConfig(tr("I pulsanti sono cambiati nel frattempo, riprova", "The buttons changed in the meantime, try again"))
    # Si assegna posto per posto: i commenti legati all'elenco non si perdono.
    for i, id_ in enumerate(ids):
        elenco[i] = per_id[id_]


def _ordina_pagine(dati, richiesta: dict, _) -> None:
    """Le prime pagine sono quelle nella barra del telefono, le altre stanno in "Altro"."""
    pagine, ids = dati["pagine"], richiesta.get("ids")
    if not isinstance(ids, list) or sorted(map(str, ids)) != sorted(pagine):
        raise ErroreConfig(tr("Le voci sono cambiate nel frattempo, riprova", "The entries changed in the meantime, try again"))
    for id_ in ids:
        pagine.move_to_end(id_)


def _sposta(dati, richiesta: dict, _) -> None:
    elenco, i = _trova(dati, richiesta.get("id"))
    arrivo = _contenitore(dati, richiesta)
    if arrivo is elenco:
        return
    if "tasti" in elenco[i] and richiesta.get("cartella") is not None:
        raise ErroreConfig(tr("Una cartella non può stare dentro un'altra", "A folder cannot go inside another one"))
    arrivo.append(elenco.pop(i))
    _togli_vuota(dati, elenco)


def _togli_vuota(dati, elenco: CommentedSeq) -> None:
    """Come sul telefono: tolto l'ultimo pulsante, la cartella sparisce."""
    if elenco:
        return
    for esterno, i in _tutti(dati):
        if esterno[i].get("tasti") is elenco:
            del esterno[i]
            return


def _raggruppa(dati, richiesta: dict, _) -> None:
    """Un pulsante lasciato sopra un altro: al posto del secondo nasce una cartella con i due."""
    elenco, i = _trova(dati, richiesta.get("id"))
    arrivo, j = _trova(dati, richiesta.get("su"))
    sotto = arrivo[j]
    if elenco[i] is sotto or not any(arrivo is p.get("tasti") for p in dati["pagine"].values()):
        raise ErroreConfig(tr("Qui non si può creare una cartella", "You cannot create a folder here"))
    if "tasti" in elenco[i] or "tasti" in sotto:
        raise ErroreConfig(tr("Una cartella non può stare dentro un'altra", "A folder cannot go inside another one"))
    nome = _nome(richiesta, "Cartella")
    usati = {e[k]["id"] for e, k in _tutti(dati)}
    sopra = elenco.pop(i)
    j = next(k for k, tasto in enumerate(arrivo) if tasto is sotto)  # può essersi spostato
    arrivo[j] = CommentedMap(
        id=_id_libero(nome, usati), nome=nome, icona="cartella", tasti=CommentedSeq([sotto, sopra])
    )
    _togli_vuota(dati, elenco)


def _crea(dati, richiesta: dict, programmi: dict[str, dict]) -> None:
    arrivo = _contenitore(dati, richiesta)
    if "programma" in richiesta:
        scelto = programmi.get(richiesta["programma"])
        if not scelto:
            raise ErroreConfig(tr("Programma non trovato sul PC", "App not found on the PC"))
        voce = {k: v for k, v in scelto.items() if v}
        voce["nome"] = _nome(richiesta, scelto["nome"][:40])
    elif "pronta" in richiesta:
        if richiesta["pronta"] not in PRONTE:
            raise ErroreConfig(tr("Azione sconosciuta", "Unknown action"))
        voce = dict(PRONTE[richiesta["pronta"]])
        voce["nome"] = _nome(richiesta, voce["nome"])
    elif "sito" in richiesta:
        try:
            sito = siti.normalizza(richiesta["sito"])
        except ValueError as errore:
            raise ErroreConfig(str(errore)) from None
        voce = {"nome": _nome({"nome": richiesta.get("nome") or siti.nome(sito)[:40]}), "sito": sito}
    elif "scorciatoia" in richiesta:
        voce = {"nome": _nome(richiesta), "icona": richiesta.get("icona", "tastiera")}
        voce["scorciatoia"] = richiesta["scorciatoia"]
    else:
        if richiesta.get("cartella") is not None:
            raise ErroreConfig(tr("Una cartella non può stare dentro un'altra", "A folder cannot go inside another one"))
        voce = {"nome": _nome(richiesta), "icona": richiesta.get("icona", "cartella")}
        voce["tasti"] = CommentedSeq()
    usati = {elenco[i]["id"] for elenco, i in _tutti(dati)}
    arrivo.append(CommentedMap(id=_id_libero(voce["nome"], usati), **voce))


def _id_libero(nome: str, usati: set[str]) -> str:
    semplice = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", semplice).strip("_")[:30] or "tasto"
    id_, n = base, 2
    while id_ in usati:
        id_, n = f"{base}_{n}", n + 1
    return id_


def _cambia(dati, richiesta: dict, _) -> None:
    elenco, i = _trova(dati, richiesta.get("id"))
    tasto = elenco[i]
    tasto["nome"] = _nome(richiesta, str(tasto.get("nome", "")))
    if "icona" in richiesta:
        if richiesta["icona"] is None:  # torna il logo del programma
            tasto.pop("icona", None)
        else:
            tasto["icona"] = richiesta["icona"]


def _lingua(dati, richiesta: dict, _) -> None:
    if richiesta.get("lingua") not in LINGUE:
        raise ErroreConfig(tr("Lingua sconosciuta", "Unknown language"))
    dati["lingua"] = richiesta["lingua"]


def _elimina(dati, richiesta: dict, _) -> None:
    elenco, i = _trova(dati, richiesta.get("id"))
    del elenco[i]
    _togli_vuota(dati, elenco)


OPERAZIONI = {
    "ordina": _ordina, "ordina_pagine": _ordina_pagine, "sposta": _sposta, "raggruppa": _raggruppa,
    "crea": _crea, "cambia": _cambia, "elimina": _elimina, "lingua": _lingua,
}  # fmt: skip


def applica(percorso: Path, richiesta: dict, programmi: dict[str, dict]) -> Config:
    """Modifica il file e restituisce la nuova configurazione. ErroreConfig se non si può."""
    prima = percorso.read_text(encoding="utf-8")
    da_testo(prima)  # se sul PC è rimasto a metà non ci si scrive sopra
    dati = _yaml().load(prima)
    cosa = richiesta.get("cosa")
    if not isinstance(cosa, str) or cosa not in OPERAZIONI:
        raise ErroreConfig(tr("Modifica sconosciuta", "Unknown change"))
    try:
        OPERAZIONI[cosa](dati, richiesta, programmi)
    except (TypeError, KeyError):  # valori di tipo sbagliato nel messaggio
        raise ErroreConfig(tr("Modifica non valida", "Invalid change")) from None
    uscita = io.StringIO()
    _yaml().dump(dati, uscita)
    dopo = uscita.getvalue()
    config = da_testo(dopo)  # mai salvare un file che poi non si riaprirebbe
    percorso.with_name("config.precedente.yaml").write_text(prima, encoding="utf-8", newline="\n")
    provvisorio = percorso.with_name("config.nuovo.yaml")
    provvisorio.write_text(dopo, encoding="utf-8", newline="\n")
    os.replace(provvisorio, percorso)
    return config
