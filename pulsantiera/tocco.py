"""Le dita sul telefono diventano tocchi sul PC, anche più di uno insieme."""

DITA = 10
SCALA = 65535  # il telefono manda le posizioni da 0 a SCALA, qualunque sia il monitor
GIU, MUOVE, SU, ANNULLA = range(4)

# I segni sono quelli di Windows; tocco_mac.py li traduce in gesti del mouse.
_IN_PORTATA, _A_CONTATTO = 0x2, 0x4
PREMUTO = 0x10000 | _IN_PORTATA | _A_CONTATTO
AGGIORNATO = 0x20000 | _IN_PORTATA | _A_CONTATTO
ALZATO = 0x40000
ANNULLATO = 0x40000 | 0x8000


class Tocco:
    """Uno per collegamento: ricorda le dita appoggiate, per poterle alzare tutte."""

    def __init__(self, riquadro: tuple[int, int, int, int], manda):
        self._x, self._y, self._larghezza, self._altezza = riquadro
        self._manda = manda
        self._giu: dict[int, tuple[int, int]] = {}

    @property
    def libero(self) -> bool:
        """Vero se nessun dito è appoggiato."""
        return not self._giu

    def gestisci(self, dita) -> None:
        """Ogni voce è [numero, fase, x, y]. Quelle non valide non fanno nulla."""
        if not isinstance(dita, list):
            return
        premute, alzate = set(), {}
        for voce in dita[:DITA]:
            if not (isinstance(voce, list) and len(voce) == 4 and all(type(v) is int for v in voce)):
                continue
            numero, fase, x, y = voce
            if not (0 <= numero < DITA and 0 <= x <= SCALA and 0 <= y <= SCALA):
                continue
            punto = (
                self._x + x * (self._larghezza - 1) // SCALA,
                self._y + y * (self._altezza - 1) // SCALA,
            )
            if fase == GIU and numero not in self._giu:
                premute.add(numero)
            elif numero not in self._giu or fase not in (GIU, MUOVE, SU, ANNULLA):
                continue
            elif fase in (SU, ANNULLA):
                alzate[numero] = ALZATO if fase == SU else ANNULLATO
            self._giu[numero] = punto
        self._istante({numero: PREMUTO for numero in premute})
        # Windows vuole il dito alzato nello stesso punto dell'ultimo aggiornamento, già mandato.
        if alzate:
            self._istante(alzate)
            for numero in alzate:
                self._giu.pop(numero, None)

    def mantieni(self) -> None:
        """Un dito fermo va ripetuto, o Windows lo considera sparito."""
        self._istante({})

    def rilascia(self) -> None:
        """Il telefono è sparito: nessun dito deve restare appoggiato."""
        if self._giu:
            self._istante({numero: ANNULLATO for numero in self._giu})
            self._giu.clear()

    def _istante(self, segni: dict[int, int]) -> None:
        contatti = [(n, segni.get(n, AGGIORNATO), *p) for n, p in sorted(self._giu.items())]
        if not contatti:
            return
        try:
            self._manda(contatti)
        except OSError:
            self._giu.clear()  # Windows ha perso il filo: si riparte dal prossimo tocco
            raise
