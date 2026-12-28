"""Esecuzione delle azioni dei tasti."""

import os
import signal
import subprocess
import time
from dataclasses import dataclass

from . import MAC, interruttori, sistema
from .lingua import tr
from .piattaforma import schede, scrivania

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
    if MAC:
        return dati.decode("utf-8", errors="replace")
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
            if scrivania.bloccato():  # il sistema la scarterebbe senza dire nulla
                return False, tr(*scrivania.AVVISO)
            scrivania.premi_scorciatoia(scrivania.leggi_scorciatoia(tasto.scorciatoia))
        else:
            scrivania.apri(tasto.programma, tasto.processo)
    except subprocess.CalledProcessError as errore:
        return False, _testo(errore.stderr).strip()[:120] or tr("rifiutato dal sistema", "refused by the system")
    except subprocess.TimeoutExpired:
        return False, tr("il sistema non risponde", "the system is not responding")
    except OSError as errore:
        return False, errore.strerror or str(errore)
    return True, ""


def _chiudi_albero(processo: subprocess.Popen) -> None:
    """Con shell=True va chiuso tutto ciò che il comando ha avviato, non solo la shell."""
    if MAC:
        try:
            os.killpg(processo.pid, signal.SIGKILL)
        except ProcessLookupError:  # ha appena finito da solo
            pass
        return
    subprocess.run(
        ["taskkill", "/T", "/F", "/PID", str(processo.pid)],
        capture_output=True,
        creationflags=NIENTE_FINESTRA,
    )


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
            start_new_session=MAC,
        )
    except OSError as errore:
        return False, str(errore)

    try:
        uscita, _ = processo.communicate(timeout=tasto.timeout)
    except subprocess.TimeoutExpired:
        _chiudi_albero(processo)
        processo.communicate()
        return False, tr(f"interrotto dopo {tasto.timeout:.0f} s", f"stopped after {tasto.timeout:.0f} s")

    durata = time.monotonic() - inizio
    if processo.returncode == 0:
        return True, f"{durata:.1f} s"
    righe = [r.strip() for r in _testo(uscita).splitlines() if r.strip()]
    return False, righe[-1][:120] if righe else tr(f"codice {processo.returncode}", f"code {processo.returncode}")
