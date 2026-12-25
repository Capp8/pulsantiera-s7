import asyncio
import os
import socket

import pytest

from pulsantiera import cifra, tunnel

CHIAVE = b"k" * 32


async def _sveglia(canale, chiave):
    """Fa la parte del telefono (Ponte.kt) e restituisce i due versi."""
    lettore, scrittore = canale
    mio = os.urandom(cifra.CASUALE)
    scrittore.write(tunnel.SVEGLIA + mio)
    assert await asyncio.wait_for(lettore.readexactly(1), 2) == tunnel.PRONTO
    suo = await lettore.readexactly(cifra.CASUALE)
    dal_pc, verso_pc = cifra.versi(chiave, mio, suo)
    return dal_pc, verso_pc


async def _scena(prova):
    canali, arrivati = asyncio.Queue(), []
    telefono = await asyncio.start_server(lambda r, w: canali.put_nowait((r, w)), "127.0.0.1", 0)

    async def eco(lettore, scrittore):
        arrivati.append(await lettore.read(100))
        scrittore.write(b"eco:" + arrivati[-1])
        await scrittore.drain()
        scrittore.close()

    server = await asyncio.start_server(eco, "127.0.0.1", 0)
    ponte = tunnel.Tunnel("127.0.0.1", server.sockets[0].getsockname()[1])
    ponte.usa(telefono.sockets[0].getsockname()[:2], CHIAVE)
    try:
        await prova(canali, arrivati)
    finally:
        ponte.usa(None)
        telefono.close()
        server.close()


def test_un_canale_svegliato_arriva_al_server_e_gli_altri_restano_pronti():
    async def prova(canali, _):
        canale = [await asyncio.wait_for(canali.get(), 2) for _ in range(tunnel.CANALI_PRONTI)][0]
        assert canali.empty()
        dal_pc, verso_pc = await _sveglia(canale, CHIAVE)
        assert await dal_pc.leggi(canale[0]) == b""  # il PC prova di avere la chiave
        canale[1].write(verso_pc.chiudi(b"ciao"))
        assert await asyncio.wait_for(dal_pc.leggi(canale[0]), 2) == b"eco:ciao"
        await asyncio.wait_for(canali.get(), 2)  # quello usato è stato rimpiazzato

    asyncio.run(_scena(prova))


def test_un_finto_telefono_non_raggiunge_il_programma():
    async def prova(canali, arrivati):
        # Con un'altra chiave non legge il PC e ciò che scrive non passa.
        canale = await asyncio.wait_for(canali.get(), 2)
        dal_pc, verso_pc = await _sveglia(canale, b"x" * 32)
        with pytest.raises(cifra.Falso):
            await dal_pc.leggi(canale[0])
        canale[1].write(verso_pc.chiudi(b"GET / HTTP/1.1\r\n\r\n"))
        assert await asyncio.wait_for(canale[0].read(), 2) == b""
        # Senza cifrare niente, come faceva la versione vecchia, nemmeno.
        canale = await asyncio.wait_for(canali.get(), 2)
        canale[1].write(tunnel.SVEGLIA + b"GET / HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n\r\n" * 3)
        await asyncio.wait_for(canale[0].read(), 2)
        assert arrivati == []

    asyncio.run(_scena(prova))


def test_pezzi_ripetuti_o_alterati_si_rifiutano():
    async def leggi(verso, dati):
        lettore = asyncio.StreamReader()
        lettore.feed_data(dati)
        lettore.feed_eof()
        return await verso.leggi(lettore)

    async def prova():
        a, _ = cifra.versi(CHIAVE, b"1" * 16, b"2" * 16)
        uno, due = a.chiudi(b"uno"), a.chiudi(b"due")
        for scritti in ([uno, uno], [due], [uno[:-1] + bytes([uno[-1] ^ 1])]):
            b, _ = cifra.versi(CHIAVE, b"1" * 16, b"2" * 16)
            with pytest.raises(cifra.Falso):
                for pezzo in scritti:
                    await leggi(b, pezzo)
        altro, _ = cifra.versi(CHIAVE, b"1" * 16, b"3" * 16)  # registrato e rimandato in un altro canale
        with pytest.raises(cifra.Falso):
            await leggi(altro, uno)

    asyncio.run(prova())


def test_a_schermo_spento_i_canali_si_controllano_di_rado():
    async def prova():
        telefono = await asyncio.start_server(lambda r, w: None, "127.0.0.1", 0)
        ponte = tunnel.Tunnel("127.0.0.1", 1)
        ponte.usa(telefono.sockets[0].getsockname()[:2], CHIAVE)
        try:
            while len(ponte._aperti) < tunnel.CANALI_PRONTI:
                await asyncio.sleep(0.01)
            for riposo, attesa in ((True, 60), (False, 4)):
                ponte.riposa(riposo)
                prese = [s.get_extra_info("socket") for s in ponte._aperti]
                assert {p.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE) for p in prese} == {attesa}
        finally:
            ponte.usa(None)
            telefono.close()

    asyncio.run(asyncio.wait_for(prova(), 5))
