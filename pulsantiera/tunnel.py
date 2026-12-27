"""Canale cifrato fra l'app sul telefono e questo programma.

È sempre il PC ad aprire alcuni canali verso l'app (dentro `adb forward` con il cavo, verso il
suo indirizzo via Wi-Fi), così sul PC non c'è nessuna porta aperta alla rete. L'app li tiene
da parte e, quando la pagina si collega, ne sveglia uno. Il programma vero viene contattato
solo dopo il primo pezzo cifrato con la chiave giusta: chi si finge il telefono resta fuori.
"""

import asyncio
import secrets
import socket
import weakref

from . import MAC, cifra

CANALI_PRONTI = 6
SVEGLIA, PRONTO = b"\x01", b"\x02"
ATTESA = 10  # secondi concessi al telefono per farsi riconoscere
# Dopo quanti secondi di silenzio si controlla se l'altro c'è ancora: macOS lo chiama in un altro modo.
SILENZIO = socket.TCP_KEEPALIVE if MAC else socket.TCP_KEEPIDLE


class Tunnel:
    def __init__(self, host: str, porta: int):
        self._server = (host, porta)
        self._attese: list[asyncio.Task] = []
        self._unioni: set[asyncio.Task] = set()
        self._aperti: weakref.WeakSet[asyncio.StreamWriter] = weakref.WeakSet()
        self._riposo = False

    def usa(self, indirizzo: tuple[str, int] | None, segreto: bytes = b"") -> None:
        """Passa a un altro indirizzo del telefono, o a nessuno. Nel ciclo di asyncio."""
        for attesa in self._attese:
            attesa.cancel()
        self._attese = (
            [asyncio.create_task(self._tieni_pronto(indirizzo, segreto)) for _ in range(CANALI_PRONTI)]
            if indirizzo
            else []
        )

    def riposa(self, riposo: bool) -> None:
        """A schermo spento i canali si controllano di rado: ogni controllo sveglia il telefono."""
        if riposo != self._riposo:
            self._riposo = riposo
            for scrittore in self._aperti:
                _segnala_se_cade(scrittore, riposo)

    async def _tieni_pronto(self, indirizzo: tuple[str, int], segreto: bytes) -> None:
        while True:
            scrittore = None
            svegliato = False
            try:
                lettore, scrittore = await asyncio.wait_for(asyncio.open_connection(*indirizzo), ATTESA)
                self._aperti.add(scrittore)
                _segnala_se_cade(scrittore, self._riposo)
                svegliato = await lettore.read(1) == SVEGLIA
                if svegliato:
                    unione = asyncio.create_task(self._unisci(lettore, scrittore, segreto))
                    self._unioni.add(unione)
                    unione.add_done_callback(self._unioni.discard)
            except OSError:
                pass
            finally:
                if scrittore and not svegliato:
                    scrittore.close()
            if not svegliato:  # app chiusa o telefono andato: si riprova con calma
                await asyncio.sleep(1)

    async def _unisci(self, dal_telefono, al_telefono, segreto: bytes) -> None:
        al_server = None
        try:
            async with asyncio.timeout(ATTESA):
                suo = await dal_telefono.readexactly(cifra.CASUALE)
                mio = secrets.token_bytes(cifra.CASUALE)
                andata, ritorno = cifra.versi(segreto, suo, mio)
                # Il pezzo vuoto dimostra al telefono che qui c'è davvero il suo PC.
                al_telefono.write(PRONTO + mio + andata.chiudi(b""))
                primo = await ritorno.leggi(dal_telefono)
            dal_server, al_server = await asyncio.open_connection(*self._server)
            al_server.write(primo)
            versi = [
                asyncio.create_task(_decifra(dal_telefono, ritorno, al_server)),
                asyncio.create_task(_cifra(dal_server, andata, al_telefono)),
            ]
            # Chiuso un verso si chiude tutto: vale per HTTP e per il WebSocket.
            await asyncio.wait(versi, return_when=asyncio.FIRST_COMPLETED)
            for verso in versi:
                verso.cancel()
        except (OSError, asyncio.IncompleteReadError):  # compresi Falso e il tempo scaduto
            pass
        finally:
            al_telefono.close()
            if al_server:
                al_server.close()


def _segnala_se_cade(scrittore: asyncio.StreamWriter, riposo: bool) -> None:
    """Via Wi-Fi un telefono che sparisce non saluta: così il PC se ne accorge in 10 secondi."""
    presa = scrittore.get_extra_info("socket")
    try:
        presa.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        presa.setsockopt(socket.IPPROTO_TCP, SILENZIO, 60 if riposo else 4)
        presa.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 2)
        presa.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 3)
    except OSError:  # appena chiuso
        pass


async def _cifra(lettore, verso: cifra.Verso, scrittore) -> None:
    try:
        while dati := await lettore.read(cifra.PEZZO):
            scrittore.write(verso.chiudi(dati))
            await scrittore.drain()
    except OSError:
        pass


async def _decifra(lettore, verso: cifra.Verso, scrittore) -> None:
    try:
        while True:
            scrittore.write(await verso.leggi(lettore))
            await scrittore.drain()
    except (OSError, asyncio.IncompleteReadError):
        pass
