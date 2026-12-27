"""Schede aperte in Chrome sul Mac, lette e comandate con gli script che Chrome accetta.

Non serve un'estensione e non si legge la cronologia. La prima volta macOS chiede il permesso di
comandare Chrome.
"""

import json
import logging
import subprocess
import threading

from AppKit import NSWorkspace

from . import mac, siti
from .lingua import tr

log = logging.getLogger("uvicorn.error")

CHROME = "com.google.Chrome"
NEGATO = "-1743"  # l'errore di macOS quando il permesso manca
COMANDI = ("nuova", "riapri", "indietro", "avanti", "ricarica")

# Chrome chiuso resta chiuso: solo "nuova" può aprirlo. Gli argomenti arrivano a parte, mai nel testo.
_SCRIPT = """
function run(argv) {
  const chrome = Application('com.google.Chrome');
  const [cosa, finestra, scheda] = argv;
  if (!chrome.running() && cosa !== 'nuova') return '[]';
  if (cosa === 'leggi') {
    return JSON.stringify(chrome.windows().map((f) => ({
      id: String(f.id()), attiva: f.activeTabIndex() - 1,
      schede: f.tabs.id().map(String), titoli: f.tabs.title(), indirizzi: f.tabs.url()
    })));
  }
  if (cosa === 'nuova') {
    if (chrome.windows.length) chrome.windows[0].tabs.push(chrome.Tab());
    else chrome.Window().make();
    chrome.activate();
    return '[]';
  }
  if (cosa === 'indietro') chrome.windows[0].activeTab.goBack();
  else if (cosa === 'avanti') chrome.windows[0].activeTab.goForward();
  else if (cosa === 'ricarica') chrome.windows[0].activeTab.reload();
  else if (cosa === 'davanti') chrome.activate();
  else {
    const f = chrome.windows().find((w) => String(w.id()) === finestra);
    const i = f ? f.tabs.id().map(String).indexOf(scheda) : -1;
    if (i < 0) return '[]';
    if (cosa === 'chiudi') f.tabs[i].close();
    else {
      f.activeTabIndex = i + 1;
      f.index = 1;
      chrome.activate();
    }
  }
  return '[]';
}
"""

_note: dict[str, str] = {}  # id -> indirizzo, dell'ultima lettura
_aperti: dict[str, tuple[str, str]] = {}  # indirizzo di un tasto -> (id, sito) della sua scheda


def _chrome_installato() -> bool:
    return NSWorkspace.sharedWorkspace().URLForApplicationWithBundleIdentifier_(CHROME) is not None


def _chiedi(*argomenti: str) -> list:
    if not _chrome_installato():
        return []
    esito = subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-", *argomenti],
        input=_SCRIPT, capture_output=True, text=True, timeout=30,
    )  # fmt: skip
    if NEGATO in esito.stderr:
        raise OSError(
            tr(
                "Permetti di comandare Chrome in Impostazioni di Sistema, Privacy e sicurezza, Automazione",
                "Allow controlling Chrome in System Settings, Privacy & Security, Automation",
            )
        )
    if esito.returncode:
        raise OSError(esito.stderr.strip()[-200:] or tr("Chrome non risponde", "Chrome is not responding"))
    return json.loads(esito.stdout)


def _righe(finestre: list[dict]) -> list[dict]:
    """Le schede come le vuole il telefono; gli indirizzi restano sul Mac, in _note."""
    righe, note = [], {}
    for numero, f in enumerate(finestre, 1):
        for i, (scheda, titolo, indirizzo) in enumerate(zip(f["schede"], f["titoli"], f["indirizzi"])):
            id_ = f"{f['id']}.{scheda}"
            note[id_] = indirizzo or ""
            righe.append({
                "id": id_, "titolo": titolo or tr("Senza titolo", "Untitled"), "finestra": numero,
                "attiva": i == f["attiva"], "suono": False,
            })  # fmt: skip
    _note.clear()
    _note.update(note)
    return righe


def leggi() -> list[dict]:
    return _righe(_chiedi("leggi"))


def apri(id_: str) -> None:
    """Mostra la scheda e porta davanti la sua finestra. Un id sconosciuto non fa nulla."""
    if id_ in _note:
        _chiedi("apri", *id_.split("."))


def chiudi(id_: str) -> None:
    if id_ in _note:
        _chiedi("chiudi", *id_.split("."))


def comanda(nome: str) -> None:
    """Nuova scheda, indietro, ricarica... sulla finestra di Chrome usata per ultima."""
    if nome == "riapri":  # non c'è fra i comandi degli script
        _chiedi("davanti")
        mac.premi_scorciatoia(mac.leggi_scorciatoia("cmd+shift+t"))
    else:
        _chiedi(nome)


def davanti() -> dict | None:
    """Titolo e indirizzo della scheda che si sta guardando, per farne un tasto."""
    for r in leggi():
        if r["attiva"]:
            indirizzo = _note[r["id"]]
            if siti.dominio(indirizzo):
                return {"titolo": r["titolo"], "indirizzo": siti.normalizza(indirizzo)}
            return None
    return None


def apri_sito(indirizzo: str, nome: str) -> None:
    """Porta alla scheda di quel sito se è già aperta, altrimenti ne apre una nuova.

    Senza Chrome si usa il browser predefinito.
    """
    if not _chrome_installato():
        mac.apri_indirizzo(indirizzo)
        return
    prima = {r["id"] for r in leggi()}
    segnata, sito = _aperti.get(indirizzo, ("", ""))
    for id_, aperto in _note.items():
        if siti.stesso(indirizzo, aperto) or (id_ == segnata and siti.dominio(aperto) == sito != ""):
            apri(id_)
            return
    mac.apri_indirizzo(indirizzo, CHROME)
    # Molti siti rimandano a un altro indirizzo: fra poco si segna dove si è arrivati davvero.
    dopo = threading.Timer(4, _ricorda, (indirizzo, prima))
    dopo.daemon = True
    dopo.start()


def _ricorda(indirizzo: str, prima: set[str]) -> None:
    try:
        nuove = [r["id"] for r in leggi() if r["attiva"] and r["id"] not in prima]
        if nuove and siti.dominio(_note[nuove[0]]):
            _aperti[indirizzo] = (nuove[0], siti.dominio(_note[nuove[0]]))
    except Exception as errore:  # al prossimo tocco si cercherà dall'indirizzo
        log.info("scheda di %s non segnata: %s", siti.dominio(indirizzo), errore)
