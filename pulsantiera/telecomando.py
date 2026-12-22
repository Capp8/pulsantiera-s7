"""Mouse e tastiera comandati dal telefono: controlla i messaggi e li passa a Windows."""

import time

from . import windows

MASSIMO_PIXEL = 4000
MASSIMO_TESTO = 5000
MODIFICATORI = {"ctrl", "shift", "alt", "win"}
AVVISO = "Finestra di amministratore: Windows non accetta clic e tasti dal telefono"


def _intero(valore) -> bool:
    return type(valore) is int and abs(valore) <= MASSIMO_PIXEL


class Telecomando:
    """Uno per collegamento: ricorda i tasti del mouse tenuti giù, per poterli rilasciare."""

    def __init__(self):
        self._giu: set[str] = set()
        self._prossimo_controllo = 0.0

    def gestisci(self, messaggio: dict) -> str | None:
        """Esegue il messaggio; quelli non validi non fanno nulla. Restituisce un avviso."""
        if "mouse" in messaggio:
            controlla = self._mouse(messaggio)
        elif "tasto" in messaggio:
            controlla = self._tasto(messaggio["tasto"], messaggio.get("con", []))
        else:
            controlla = self._testo(messaggio.get("testo"))
        # Windows scarta in silenzio l'input diretto a finestre con più privilegi.
        if controlla and time.monotonic() > self._prossimo_controllo:
            self._prossimo_controllo = time.monotonic() + 1
            if windows.finestra_protetta():
                self._prossimo_controllo += 10
                return AVVISO
        return None

    def _mouse(self, m: dict) -> bool:
        gesto, x, y, tasto = m["mouse"], m.get("x"), m.get("y"), m.get("tasto")
        if gesto in ("muovi", "rotella"):
            if _intero(x) and _intero(y):
                (windows.muovi_mouse if gesto == "muovi" else windows.rotella)(x, y)
            return False
        if not isinstance(tasto, str) or tasto not in windows.TASTI_MOUSE:
            return False
        if gesto == "clic":
            windows.tasto_mouse(tasto, True)
            windows.tasto_mouse(tasto, False)
        elif gesto == "giu":
            self._giu.add(tasto)
            windows.tasto_mouse(tasto, True)
        elif gesto == "su" and tasto in self._giu:
            self._giu.discard(tasto)
            windows.tasto_mouse(tasto, False)
        else:
            return False
        return True

    def _tasto(self, nome, con) -> bool:
        if not isinstance(nome, str) or not isinstance(con, list):
            return False
        if not all(isinstance(c, str) and c in MODIFICATORI for c in con):
            return False
        codici = windows.codici_tasto(nome)
        if codici is None:
            return False
        prima = tuple(windows.TASTI_VIRTUALI[c] for c in con)
        windows.premi_scorciatoia(prima + tuple(c for c in codici if c not in prima))
        return True

    def _testo(self, testo) -> bool:
        if not isinstance(testo, str) or not 0 < len(testo) <= MASSIMO_TESTO:
            return False
        windows.scrivi(testo)
        return True

    def rilascia(self) -> None:
        """Il telefono è sparito: nessun tasto del mouse deve restare premuto."""
        for tasto in self._giu:
            windows.tasto_mouse(tasto, False)
        self._giu.clear()
