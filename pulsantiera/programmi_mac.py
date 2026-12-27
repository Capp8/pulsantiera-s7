"""Programmi installati sul Mac, dalle cartelle Applicazioni: da qui si creano i tasti nuovi."""

from pathlib import Path

from AppKit import NSWorkspace
from Foundation import NSFileManager

CARTELLE = ("/Applications", "/System/Applications", "~/Applications")
FINDER = Path("/System/Library/CoreServices/Finder.app")


def _app() -> list[Path]:
    """I programmi delle cartelle e delle loro sottocartelle, come Utility."""
    trovate = [FINDER]
    for cartella in (Path(c).expanduser() for c in CARTELLE):
        trovate += cartella.glob("*.app")
        trovate += (a for a in cartella.glob("*/*.app") if a.parent.suffix != ".app")
    return [a for a in trovate if not a.name.startswith(".")]


def installato(programma: str) -> bool:
    """Se il Mac ha questo programma, indicato con il nome o con il percorso come in config.yaml."""
    return Path(programma).exists() or bool(NSWorkspace.sharedWorkspace().fullPathForApplication_(programma))


def elenco() -> dict[str, dict]:
    """Identificativo -> nome, programma e processo, in ordine alfabetico."""
    file = NSFileManager.defaultManager()
    trovati = {}
    for app in _app():
        nome = str(file.displayNameAtPath_(str(app))).removesuffix(".app")
        trovati[str(app)] = {"nome": nome, "programma": str(app), "processo": None}
    return dict(sorted(trovati.items(), key=lambda v: v[1]["nome"].casefold()))
