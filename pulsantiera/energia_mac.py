"""Spegnimento, riavvio, sospensione e schermo del Mac."""

import subprocess


def _esegui(*comando: str) -> None:
    # La prima volta macOS chiede il permesso di comandare System Events: bisogna dare il tempo di rispondere.
    subprocess.run(comando, check=True, capture_output=True, timeout=60)


def _chiedi_al_mac(cosa: str) -> None:
    # Come dal menu Apple: se c'è un documento non salvato il programma si ferma e lo chiede.
    _esegui("/usr/bin/osascript", "-e", f'tell application "System Events" to {cosa}')


def spegni() -> None:
    _chiedi_al_mac("shut down")


def riavvia() -> None:
    _chiedi_al_mac("restart")


def sospendi() -> None:
    _esegui("/usr/bin/pmset", "sleepnow")


def schermo() -> None:
    _esegui("/usr/bin/pmset", "displaysleepnow")
