"""La lingua della pulsantiera, una sola per PC e telefono. Si sceglie dal telefono e sta in config.yaml.

I testi scritti qui sul PC hanno le due lingue una accanto all'altra, con tr(). Quelli della pagina sono in
pagina/inglese.js, quelli dell'app in android/app/src/main/res/values (inglese) e values-it.
"""

import ctypes

from . import MAC

LINGUE = ("it", "en")
attuale = "it"


def del_computer() -> str:
    """Italiano se lo è Windows o macOS, altrimenti inglese."""
    if MAC:
        from Foundation import NSLocale

        return "it" if str(NSLocale.preferredLanguages()[0]).startswith("it") else "en"
    return "it" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x10 else "en"


def usa(lingua: str | None) -> bool:
    """Vero se la lingua è cambiata. None: nessuno l'ha ancora scelta, si usa quella del computer."""
    global attuale
    prima, attuale = attuale, lingua or del_computer()
    return attuale != prima


def tr(italiano: str, inglese: str) -> str:
    return inglese if attuale == "en" else italiano


# I nomi già pronti di pagine e tasti. In config.yaml restano in italiano e si traducono solo mostrandoli:
# così si può cambiare lingua quando si vuole, e i nomi scritti dall'utente non si toccano.
NOMI = {
    "Principale": "Main",
    "Tastiera": "Keyboard",
    "Schede": "Tabs",
    "Schede di Chrome": "Chrome tabs",
    "Strumenti": "Tools",
    "Volumi": "Volumes",
    "Temperature": "Temperatures",
    "Sistema": "System",
    "Impostazioni": "Settings",
    "Microfono": "Microphone",
    "Telecamera": "Camera",
    "Play / Pausa": "Play / Pause",
    "Esplora risorse": "File Explorer",
    "Terminale": "Terminal",
    "Precedente": "Previous",
    "Successivo": "Next",
    "Annulla": "Undo",
    "Ripeti": "Redo",
    "Taglia": "Cut",
    "Copia": "Copy",
    "Incolla": "Paste",
    "Seleziona tutto": "Select all",
    "Salva": "Save",
    "Trova": "Find",
    "Stampa": "Print",
    "Appunti": "Clipboard",
    "Cattura": "Screenshot",
    "Registra schermo": "Record screen",
    "Mostra desktop": "Show desktop",
    "Tutte le finestre": "All windows",
    "Cambia finestra": "Switch window",
    "Cambia programma": "Switch app",
    "Chiudi finestra": "Close window",
    "Schermo intero": "Full screen",
    "Proietta": "Project",
    "Impostazioni PC": "PC settings",
    "Impostazioni Mac": "Mac settings",
    "Gestione attività": "Task Manager",
    "Monitoraggio Attività": "Activity Monitor",
    "Blocca PC": "Lock PC",
    "Blocca Mac": "Lock Mac",
    "Spegni monitor": "Turn off monitor",
    "Sospendi": "Sleep",
    "Riavvia": "Restart",
    "Spegni PC": "Shut down PC",
    "Spegni Mac": "Shut down Mac",
    "Cartella": "Folder",
}


def nome(testo: str) -> str:
    return tr(testo, NOMI.get(testo, testo))
