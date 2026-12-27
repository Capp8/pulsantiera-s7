"""Le dita sul telefono comandano il mouse: macOS non accetta tocchi simulati.

Un dito tocca e trascina, tenuto fermo fa il clic destro, due dita scorrono. Il tasto si preme
solo quando si capisce che cosa sta facendo il dito: due dita appoggiate quasi insieme non
devono far partire un clic.
"""

import time

from . import mac
from .tocco import ALZATO, ANNULLATO, PREMUTO

FERMO = 6  # punti sotto i quali il dito non si è mosso
LUNGO = 0.6  # secondi: un dito fermo così a lungo vale il clic destro


class Mano:
    def __init__(self, mouse=mac, orologio=time.monotonic):
        self._mouse, self._orologio = mouse, orologio
        self._da_capo()

    def _da_capo(self) -> None:
        self._inizio = None  # (punto, quando) del dito di cui non si sa ancora l'intenzione
        self._preme = False
        self._centro = None  # punto in mezzo alle due dita che scorrono
        self._finito = False  # il gesto è già stato riconosciuto: si aspetta che le dita si alzino

    def inietta(self, contatti: list[tuple[int, int, int, int]]) -> None:
        """Un istante con tutte le dita: (numero, segni, x, y) in punti."""
        giu = [(x, y) for _, segni, x, y in contatti if segni not in (ALZATO, ANNULLATO)]
        if len(giu) >= 2:
            self._scorre(giu)
        elif giu and not self._finito:
            self._un_dito(giu[0], nuovo=contatti[0][1] == PREMUTO)
        elif not giu:
            self._alza(annullato=any(segni == ANNULLATO for _, segni, *_ in contatti))

    def _un_dito(self, punto: tuple[int, int], nuovo: bool) -> None:
        ora = self._orologio()
        if self._preme:
            self._mouse.muovi_a(*punto)
        elif nuovo or self._inizio is None:
            self._inizio = (punto, ora)
            self._mouse.muovi_a(*punto)
        elif max(abs(a - b) for a, b in zip(punto, self._inizio[0])) > FERMO:
            self._preme = True  # si trascina dal punto in cui il dito si era appoggiato
            self._mouse.tasto_mouse("sinistro", True)
            self._mouse.muovi_a(*punto)
        elif ora - self._inizio[1] > LUNGO:
            self._finito = True
            self._clic("destro")

    def _scorre(self, giu: list[tuple[int, int]]) -> None:
        self._lascia()
        centro = tuple(sum(assi) / len(giu) for assi in zip(*giu))
        if self._centro:
            # La pagina segue le dita: verso il basso si torna in alto.
            self._mouse.scorri(self._centro[0] - centro[0], centro[1] - self._centro[1])
        self._centro, self._finito = centro, True

    def _alza(self, annullato: bool) -> None:
        if self._preme:
            self._lascia()
        elif self._inizio and not self._finito and not annullato:
            self._clic("sinistro")
        self._da_capo()

    def _lascia(self) -> None:
        if self._preme:
            self._preme = False
            self._mouse.tasto_mouse("sinistro", False)

    def _clic(self, tasto: str) -> None:
        self._mouse.tasto_mouse(tasto, True)
        self._mouse.tasto_mouse(tasto, False)


inietta = Mano().inietta
