"""Gli schermi del PC sul telefono: manda un monitor e ne riceve i tocchi.

Verso il telefono: un messaggio con la misura, poi un fotogramma H.264 per messaggio, con
davanti il suo numero. Dal telefono: "preso" (entrato nel decodificatore), "visto" (mostrato)
e "tocchi". Se il telefono resta indietro non si fotografa: il ritardo non si accumula.
"""

import asyncio
import json
import logging
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress

from fastapi import WebSocket, WebSocketDisconnect

from . import MAC
from .lingua import tr
from .piattaforma import Codificatore, Foto, inietta, monitor_collegati, schermo_virtuale, scrivania
from .tocco import Tocco

log = logging.getLogger("uvicorn.error")

FPS = 30
IN_VOLO = 3  # fotogrammi mandati e non ancora presi dal telefono
RIPETI = 3  # dopo l'ultimo cambiamento: il decodificatore può trattenere un fotogramma
RESOCONTO = 5  # secondi fra una riga di misure e l'altra


class Cambiato(OSError):
    """Il monitor è stato staccato, spostato o ha cambiato misura: i tocchi finirebbero altrove."""


COPIA, AGGIUNTIVO = "copia", "aggiuntivo"


def schermi() -> dict[str, str]:
    """Gli schermi che il telefono può mostrare: i monitor veri, da copiare, e per ultimo quello
    aggiuntivo, che esiste solo per il telefono e c'è anche quando è spento."""
    virtuale = schermo_virtuale.nome()
    trovati = {nome: COPIA for nome in monitor_collegati() if nome != virtuale}
    return trovati | {virtuale: AGGIUNTIVO} if virtuale else trovati


class Sorgente:
    """Foto e compressione. Va creata e usata sempre nello stesso thread."""

    def __init__(self, riquadro: tuple[int, int, int, int]):
        self._foto = Foto(riquadro)
        self._codificatore = Codificatore(riquadro[2], riquadro[3], FPS)
        self._ultima = b""
        self._ripetizioni = 0

    def fotogramma(self) -> bytes | None:
        """Il prossimo fotogramma compresso, o None se sullo schermo non è cambiato nulla."""
        foto = self._foto.scatta()
        if foto != self._ultima:
            self._ultima, self._ripetizioni = foto, RIPETI
        elif self._ripetizioni:
            self._ripetizioni -= 1
        else:
            return None
        return self._codificatore.comprimi(self._foto.indirizzo) or None

    def chiudi(self) -> None:
        self._codificatore.chiudi()
        self._foto.chiudi()


class Sessione:
    def __init__(self, ws: WebSocket, nome: str, riquadro: tuple[int, int, int, int]):
        self.ws = ws
        self.nome = nome
        self.riquadro = riquadro
        self.tocco = Tocco(riquadro, inietta)
        self.numero = self.preso = 0
        self.partenze: dict[int, float] = {}
        self.ritardi: list[float] = []

    async def manda(self) -> None:
        ciclo = asyncio.get_running_loop()
        # Un thread solo: su Windows le foto e il codificatore restano sempre lì.
        with ThreadPoolExecutor(1) as esecutore:
            sorgente = await ciclo.run_in_executor(esecutore, Sorgente, self.riquadro)
            try:
                await self.ws.send_json({"schermo": self.riquadro[2:]})
                inizio_conto, cpu, mandati, byte, lavoro = time.perf_counter(), time.process_time(), 0, 0, 0.0
                while True:
                    inizio = time.perf_counter()
                    if self.numero - self.preso < IN_VOLO:
                        dati = await ciclo.run_in_executor(esecutore, sorgente.fotogramma)
                        if dati:
                            lavoro += time.perf_counter() - inizio
                            self.numero += 1
                            self.partenze[self.numero] = inizio
                            self.partenze.pop(self.numero - 100, None)  # mai mostrati: non si accumulano
                            mandati, byte = mandati + 1, byte + len(dati)
                            await self.ws.send_bytes(self.numero.to_bytes(4, "big") + dati)
                    passato = time.perf_counter() - inizio_conto
                    if passato >= RESOCONTO:
                        log.info(
                            "schermo: %.1f fps, %.1f Mbit/s, %.0f ms per fotogramma, ritardo %s ms, "
                            "processore %.0f%% di un core",
                            mandati / passato,
                            byte * 8 / passato / 1e6,
                            lavoro / mandati * 1000 if mandati else 0,
                            f"{statistics.median(self.ritardi) * 1000:.0f}" if self.ritardi else "-",
                            (time.process_time() - cpu) / passato * 100,
                        )
                        inizio_conto, cpu, mandati, byte, lavoro = time.perf_counter(), time.process_time(), 0, 0, 0.0
                        self.ritardi.clear()
                    await asyncio.sleep(max(0.002, 1 / FPS - (time.perf_counter() - inizio)))
            finally:
                esecutore.submit(sorgente.chiudi)

    async def ricevi(self) -> None:
        while True:
            try:
                messaggio = json.loads(await self.ws.receive_text())
            except ValueError:
                continue
            if not isinstance(messaggio, dict):
                continue
            if type(messaggio.get("preso")) is int:
                self.preso = min(messaggio["preso"], self.numero)
            elif type(messaggio.get("visto")) is int:
                partenza = self.partenze.pop(messaggio["visto"], None)
                if partenza:
                    self.ritardi.append(time.perf_counter() - partenza)
            elif "tocchi" in messaggio:
                # Al primo dito: come per il mouse, con una finestra protetta davanti il tocco andrebbe perso.
                if self.tocco.libero and scrivania.bloccato():
                    log.warning("tocco: %s", tr(*scrivania.AVVISO))
                self._tocca(self.tocco.gestisci, messaggio["tocchi"])

    async def mantieni(self) -> None:
        while True:
            await asyncio.sleep(0.05)
            self._tocca(self.tocco.mantieni)

    async def sorveglia(self) -> None:
        while monitor_collegati().get(self.nome) == self.riquadro:
            await asyncio.sleep(1)
        raise Cambiato("gli schermi del PC sono cambiati")

    def _tocca(self, funzione, *valori) -> None:
        # Senza thread, come il mouse: dura microsecondi e l'ordine va rispettato.
        try:
            funzione(*valori)
        except OSError as errore:
            log.warning("tocco: %s", errore)


async def _rifiuta(ws: WebSocket, motivo: str) -> None:
    # Il telefono può essersene già andato.
    with suppress(WebSocketDisconnect, RuntimeError):
        await ws.send_json({"avviso": motivo})
        await ws.close()


async def servi(ws: WebSocket, quale: int) -> None:
    """Lo schermo numero `quale`: 1 è il principale. Quello virtuale si accende solo qui."""
    nomi = list(schermi())
    if not 1 <= quale <= len(nomi):
        await _rifiuta(ws, tr("Questo schermo non è collegato al PC", "This screen is not connected to the PC"))
    elif nomi[quale - 1] != schermo_virtuale.nome():
        await _mostra(ws, nomi[quale - 1])
    else:
        try:
            async with schermo_virtuale.acceso() as nome:
                await _mostra(ws, nome)
        except OSError as errore:
            log.warning("schermo virtuale: %s", errore)
            await _rifiuta(
                ws,
                tr(
                    "Il PC non riesce ad accendere lo schermo aggiuntivo",
                    "The PC cannot turn on the additional screen",
                ),
            )


async def _mostra(ws: WebSocket, nome: str) -> None:
    riquadro = monitor_collegati().get(nome)
    if riquadro is None:  # staccato in questo momento
        await _rifiuta(ws, tr("Questo schermo non è collegato al PC", "This screen is not connected to the PC"))
        return
    sessione = Sessione(ws, nome, riquadro)
    log.info("schermo: mando %s, %dx%d", nome.lstrip("\\."), *riquadro[2:])
    azioni = (sessione.manda, sessione.ricevi, sessione.mantieni, sessione.sorveglia)
    lavori = [asyncio.create_task(azione()) for azione in azioni]
    try:
        finiti, _ = await asyncio.wait(lavori, return_when=asyncio.FIRST_COMPLETED)
        for lavoro in finiti:
            errore = lavoro.exception()
            if errore and not isinstance(errore, (WebSocketDisconnect, RuntimeError)):
                log.warning("schermo: %s", errore)
                # Sul telefono deve comparire il perché, non solo lo schermo che si chiude.
                if isinstance(errore, Cambiato):
                    motivo = tr(
                        "Gli schermi del PC sono cambiati: riapri quello che vuoi",
                        "The PC screens have changed: open the one you want again",
                    )
                elif MAC and isinstance(errore, PermissionError):  # c'è scritto quale permesso dare
                    motivo = str(errore)
                else:
                    motivo = tr(
                        "Il PC non riesce a mandare lo schermo (è bloccato?)",
                        "The PC cannot send the screen (is it locked?)",
                    )
                await _rifiuta(ws, motivo)
    finally:
        for lavoro in lavori:
            lavoro.cancel()
        try:
            # Non gather: se nel frattempo viene interrotto anche questo, ne cambierebbe l'interruzione.
            await asyncio.wait(lavori)
        finally:
            sessione._tocca(sessione.tocco.rilascia)
            log.info("schermo: chiuso")
