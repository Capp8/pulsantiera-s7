"""Esecuzione delle azioni dei tasti."""

import subprocess
import time
from dataclasses import dataclass

from . import interruttori, schede, sistema, windows

NIENTE_FINESTRA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class Tasto:
    """Un tasto di config.yaml: è impostata una sola fra le azioni."""

    id: str
    nome: str
    comando: str | None = None
    cartella: str | None = None
    timeout: float = 120
    scorciatoia: str | None = None
    programma: str | None = None
    processo: str | None = None
    interruttore: str | None = None
    sistema: str | None = None
    sito: str | None = None
    icona: str | None = None
    mostra_esito: bool = False
    tasti: tuple["Tasto", ...] | None = None  # è una cartella: si apre sul telefono


def _testo(dati: bytes) -> str:
    # npm, git e simili scrivono in UTF-8, i comandi di Windows nella codepage OEM.
    try:
        return dati.decode("utf-8")
    except UnicodeDecodeError:
        return dati.decode("oem", errors="replace")


def esegui(tasto: Tasto) -> tuple[bool, str]:
    """Esegue l'azione e restituisce (riuscito, dettaglio). Blocca: usare un thread."""
    if tasto.comando:
        return _comando(tasto)
    try:
        if tasto.interruttore:
            interruttori.commuta(tasto.interruttore)
        elif tasto.sistema:
            sistema.esegui(tasto.sistema)
        elif tasto.sito:
            schede.apri_sito(tasto.sito, tasto.nome)
        elif tasto.scorciatoia:
            windows.premi_scorciatoia(windows.leggi_scorciatoia(tasto.scorciatoia))
        else:
            windows.apri(tasto.programma, tasto.processo)
    except subprocess.CalledProcessError as errore:
        return False, _testo(errore.stderr).strip()[:120] or "rifiutato da Windows"
    except OSError as errore:
        return False, errore.strerror or str(errore)
    return True, ""


def _comando(tasto: Tasto) -> tuple[bool, str]:
    inizio = time.monotonic()
    try:
        processo = subprocess.Popen(
            tasto.comando,
            shell=True,
            cwd=tasto.cartella,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=NIENTE_FINESTRA,
        )
    except OSError as errore:
        return False, str(errore)

    try:
        uscita, _ = processo.communicate(timeout=tasto.timeout)
    except subprocess.TimeoutExpired:
        # Con shell=True va chiuso tutto l'albero, non solo cmd.exe.
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(processo.pid)],
            capture_output=True,
            creationflags=NIENTE_FINESTRA,
        )
        processo.communicate()
        return False, f"interrotto dopo {tasto.timeout:.0f} s"

    durata = time.monotonic() - inizio
    if processo.returncode == 0:
        return True, f"{durata:.1f} s"
    righe = [r.strip() for r in _testo(uscita).splitlines() if r.strip()]
    return False, righe[-1][:120] if righe else f"codice {processo.returncode}"
