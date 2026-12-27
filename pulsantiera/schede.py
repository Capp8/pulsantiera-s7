"""Schede aperte in Chrome, lette e comandate con l'accessibilità di Windows.

Non serve un'estensione e non si legge la cronologia: solo i titoli scritti sulle schede e,
per i tasti che aprono un sito, l'indirizzo che si vede nella barra. A schermo intero Chrome nasconde la barra, quindi si vede solo la scheda attiva.
"""

import logging
import os
import re
import threading
import time

import comtypes.client

from . import siti, windows
from .com import thread_com
from .lingua import tr

log = logging.getLogger("uvicorn.error")

CHROME = "chrome.exe"
MASSIMO_NODI = 1500  # una finestra normale ne ha un centinaio
# Chrome aggiunge al titolo note come "- Utilizzo memoria: 120 MB".
NOTE = re.compile(r"\s[-–—]\s(utilizzo( della)? memoria|memory usage|memoria utilizzata)\b.*$", re.I)
SUONO = re.compile(r"\s[-–—]\s(riproduzione( di)? audio.*|audio playing|audio disattivato|audio muted)$", re.I)
COMANDI = {
    "nuova": "ctrl+t",
    "riapri": "ctrl+shift+t",
    "indietro": "alt+sinistra",
    "avanti": "alt+destra",
    "ricarica": "ctrl+r",
}

_nel_thread = thread_com("schede")
_uia = None
_note: dict[str, tuple[object, int]] = {}  # id -> (elemento, finestra), dell'ultima lettura
_aperti: dict[str, tuple[str, str]] = {}  # indirizzo di un tasto -> (id, sito) della sua scheda


def _interfaccia():
    global _uia
    if _uia is None:
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as api

        _uia = (api, comtypes.client.CreateObject(api.CUIAutomation, interface=api.IUIAutomation))
    return _uia


def _figli(cammino, elemento):
    figlio = cammino.GetFirstChildElement(elemento)
    while figlio:
        yield figlio
        figlio = cammino.GetNextSiblingElement(figlio)


def _elementi_scheda(finestra: int) -> list:
    """Cerca nella cornice di Chrome senza entrare nelle pagine, che sono enormi."""
    api, uia = _interfaccia()
    trovate, da_vedere, visti = [], [uia.ElementFromHandle(finestra)], 0
    while da_vedere and visti < MASSIMO_NODI:
        elemento = da_vedere.pop()
        visti += 1
        tipo = elemento.CurrentControlType
        if tipo == api.UIA_TabItemControlTypeId:
            trovate.append(elemento)
        elif tipo not in (api.UIA_DocumentControlTypeId, api.UIA_ButtonControlTypeId):
            da_vedere.extend(reversed(list(_figli(uia.ControlViewWalker, elemento))))
    return trovate


def pulisci(titolo: str) -> tuple[str, bool]:
    """Titolo senza le note di Chrome, e se la scheda sta suonando."""
    titolo = NOTE.sub("", titolo)
    pulito = SUONO.sub("", titolo)
    return pulito.strip() or tr("Senza titolo", "Untitled"), pulito != titolo


@_nel_thread
def leggi() -> list[dict]:
    return _leggi()


def _leggi() -> list[dict]:
    api, _ = _interfaccia()
    note, righe = {}, []
    for numero, finestra in enumerate(windows.finestre_di(CHROME), 1):
        try:
            elementi = _elementi_scheda(finestra)
            for e in elementi:
                id_ = ".".join(map(str, e.GetRuntimeId()))
                titolo, suono = pulisci(e.CurrentName or "")
                attiva = bool(e.GetCurrentPropertyValue(api.UIA_SelectionItemIsSelectedPropertyId))
                note[id_] = (e, finestra)
                righe.append(_riga(id_, titolo, numero, attiva, suono))
        except comtypes.COMError:  # finestra chiusa mentre la si leggeva
            continue
        if not elementi:
            id_ = f"finestra-{finestra}"
            titolo = re.sub(r" [-–—] Google Chrome$", "", windows.titolo(finestra))
            note[id_] = (None, finestra)
            righe.append(_riga(id_, titolo, numero, True, False))
    _note.clear()
    _note.update(note)
    return righe


def _riga(id_: str, titolo: str, finestra: int, attiva: bool, suono: bool) -> dict:
    return {"id": id_, "titolo": titolo, "finestra": finestra, "attiva": attiva, "suono": suono}


@_nel_thread
def apri(id_: str) -> None:
    """Mostra la scheda e porta davanti la sua finestra. Un id sconosciuto non fa nulla."""
    elemento, finestra = _note.get(id_, (None, None))
    if finestra is None:
        return
    if elemento:
        _seleziona(elemento)
    windows.porta_davanti(finestra)


def _seleziona(elemento) -> None:
    api, _ = _interfaccia()
    _schema(elemento, api.UIA_SelectionItemPatternId, api.IUIAutomationSelectionItemPattern).Select()


def _barra(finestra: int) -> str:
    """L'indirizzo della scheda attiva come lo scrive Chrome, "" a schermo intero."""
    api, uia = _interfaccia()
    da_vedere, visti = [uia.ElementFromHandle(finestra)], 0
    while da_vedere and visti < MASSIMO_NODI:
        elemento = da_vedere.pop()
        visti += 1
        tipo = elemento.CurrentControlType
        if tipo == api.UIA_EditControlTypeId:
            valore = _schema(elemento, api.UIA_ValuePatternId, api.IUIAutomationValuePattern).CurrentValue
            return valore or ""
        if tipo not in (api.UIA_DocumentControlTypeId, api.UIA_TabItemControlTypeId):
            da_vedere.extend(reversed(list(_figli(uia.ControlViewWalker, elemento))))
    return ""


@_nel_thread
def apri_sito(indirizzo: str, nome: str) -> None:
    """Porta alla scheda di quel sito se è già aperta, altrimenti ne apre una nuova."""
    righe = _leggi()
    if _ritrova(indirizzo, nome, righe):
        return
    # L'indirizzo è controllato da siti.normalizza: niente spazi né virgolette, solo http e https.
    os.startfile(CHROME, arguments=indirizzo)
    # Molti siti rimandano a un altro indirizzo: fra poco si segna dove si è arrivati davvero.
    dopo = threading.Timer(4, _ricorda, (indirizzo, {r["id"] for r in righe}))
    dopo.daemon = True
    dopo.start()


def _ritrova(indirizzo: str, nome: str, righe: list[dict]) -> bool:
    segnata, sito = _aperti.get(indirizzo, ("", ""))
    parole = [p for p in (siti.semplice(nome), siti.semplice(siti.nome(indirizzo))) if len(p) > 2]

    def giusta(id_: str, finestra: int) -> bool:
        barra = _barra(finestra)
        return siti.stesso(indirizzo, barra) or (id_ == segnata and siti.dominio(barra) == sito != "")

    def si_chiama(titolo: str) -> bool:
        return any(p in siti.semplice(titolo) for p in parole)

    attive = {}
    for r in (r for r in righe if r["attiva"]):
        elemento, finestra = _note[r["id"]]
        attive[finestra] = elemento
        # A schermo intero la barra non c'è: basta il titolo della finestra.
        if giusta(r["id"], finestra) or (not elemento and si_chiama(r["titolo"])):
            windows.porta_davanti(finestra)
            return True
    dietro = [r for r in righe if not r["attiva"] and (r["id"] == segnata or si_chiama(r["titolo"]))]
    for r in sorted(dietro, key=lambda r: r["id"] != segnata)[:4]:
        elemento, finestra = _note[r["id"]]
        _seleziona(elemento)
        for _ in range(6):  # il tempo che la barra mostri l'indirizzo della scheda scelta
            time.sleep(0.1)
            if giusta(r["id"], finestra):
                windows.porta_davanti(finestra)
                return True
        if attive.get(finestra):
            _seleziona(attive[finestra])  # non era lei: si torna dov'era
    return False


def _ricorda(indirizzo: str, prima: set[str]) -> None:
    try:
        _segna_nuova(indirizzo, prima)
    except Exception as errore:  # al prossimo tocco si cercherà dal titolo
        log.info("scheda di %s non segnata: %s", siti.dominio(indirizzo), errore)


@_nel_thread
def _segna_nuova(indirizzo: str, prima: set[str]) -> None:
    for r in _leggi():
        if r["attiva"] and r["id"] not in prima:
            sito = siti.dominio(_barra(_note[r["id"]][1]))
            if sito:
                _aperti[indirizzo] = (r["id"], sito)
                return


@_nel_thread
def davanti() -> dict | None:
    """Titolo e indirizzo della scheda che si sta guardando, per farne un tasto."""
    for r in _leggi():
        if r["attiva"]:
            barra = _barra(_note[r["id"]][1])
            if siti.dominio(barra):
                return {"titolo": r["titolo"], "indirizzo": siti.normalizza(barra)}
            return None
    return None


@_nel_thread
def chiudi(id_: str) -> None:
    api, uia = _interfaccia()
    elemento, _ = _note.get(id_, (None, None))
    if not elemento:
        return
    for figlio in _figli(uia.ControlViewWalker, elemento):
        if figlio.CurrentClassName == "TabCloseButton":
            _schema(figlio, api.UIA_InvokePatternId, api.IUIAutomationInvokePattern).Invoke()
            return


def _schema(elemento, id_: int, interfaccia):
    return elemento.GetCurrentPattern(id_).QueryInterface(interfaccia)


def comanda(nome: str) -> None:
    """Nuova scheda, indietro, ricarica... sulla finestra di Chrome usata per ultima."""
    finestre = windows.finestre_di(CHROME)
    if not finestre:
        os.startfile(CHROME)
        return
    windows.porta_davanti(finestre[0])
    windows.attendi_davanti(finestre[0])
    windows.premi_scorciatoia(windows.leggi_scorciatoia(COMANDI[nome]))
