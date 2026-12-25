"""Secondo schermo (prototipo): manda al telefono il secondo monitor e ne riceve i tocchi.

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

from .h264 import Codificatore
from .schermo_windows import Foto, secondo_monitor
from .tocco import Tocco

log = logging.getLogger("uvicorn.error")

FPS = 30
IN_VOLO = 3  # fotogrammi mandati e non ancora presi dal telefono
RIPETI = 3  # dopo l'ultimo cambiamento: il decodificatore può trattenere un fotogramma
RESOCONTO = 5  # secondi fra una riga di misure e l'altra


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
    def __init__(self, ws: WebSocket, riquadro: tuple[int, int, int, int]):
        self.ws = ws
        self.riquadro = riquadro
        self.tocco = Tocco(riquadro)
        self.numero = self.preso = 0
        self.partenze: dict[int, float] = {}
        self.ritardi: list[float] = []

    async def manda(self) -> None:
        ciclo = asyncio.get_running_loop()
        # Un thread solo: le foto e il codificatore di Windows restano sempre lì.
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
                self._tocca(self.tocco.gestisci, messaggio["tocchi"])

    async def mantieni(self) -> None:
        while True:
            await asyncio.sleep(0.05)
            self._tocca(self.tocco.mantieni)

    def _tocca(self, funzione, *valori) -> None:
        # Senza thread, come il mouse: dura microsecondi e l'ordine va rispettato.
        try:
            funzione(*valori)
        except OSError as errore:
            log.warning("tocco: %s", errore)


async def servi(ws: WebSocket) -> None:
    riquadro = secondo_monitor()
    if riquadro is None:
        await ws.send_json({"avviso": "Al PC non è collegato un secondo monitor"})
        await ws.close()
        return
    sessione = Sessione(ws, riquadro)
    log.info("schermo: mando il monitor %dx%d", *riquadro[2:])
    lavori = [asyncio.create_task(f()) for f in (sessione.manda, sessione.ricevi, sessione.mantieni)]
    try:
        finiti, _ = await asyncio.wait(lavori, return_when=asyncio.FIRST_COMPLETED)
        for lavoro in finiti:
            errore = lavoro.exception()
            if errore and not isinstance(errore, (WebSocketDisconnect, RuntimeError)):
                log.warning("schermo: %s", errore)
                # Sul telefono deve comparire il perché, non solo lo schermo che si chiude.
                with suppress(WebSocketDisconnect, RuntimeError):
                    await ws.send_json({"avviso": "Il PC non riesce a mandare lo schermo (è bloccato?)"})
                    await ws.close()
    finally:
        for lavoro in lavori:
            lavoro.cancel()
        await asyncio.gather(*lavori, return_exceptions=True)
        sessione._tocca(sessione.tocco.rilascia)
        log.info("schermo: chiuso")
