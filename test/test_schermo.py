import asyncio
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from pulsantiera import MAC, schermo, server
from pulsantiera.piattaforma import schermo_virtuale
from pulsantiera.tocco import ANNULLA, GIU, MUOVE, SCALA, SU, Tocco

PREMUTO, AGGIORNATO, ALZATO, ANNULLATO = 0x10006, 0x20006, 0x40000, 0x48000
solo_windows = pytest.mark.skipif(MAC, reason="su Mac lo schermo aggiuntivo non c'è")


@pytest.fixture(autouse=True)
def senza_schermo_virtuale(monkeypatch):
    """I test non devono mai accendere o staccare gli schermi veri di chi li lancia."""
    if MAC:
        return
    monkeypatch.setattr(schermo_virtuale, "nome", lambda: None)
    monkeypatch.setattr(schermo_virtuale, "_cerca", lambda: None)
    monkeypatch.setattr(schermo_virtuale, "_guardano", 0)
    monkeypatch.setattr(schermo_virtuale, "_spegnimento", None)


def apri(indirizzo):
    return TestClient(server.app, base_url=server.ORIGINE).websocket_connect(
        f"ws://{server.HOST}:{server.PORTA}{indirizzo}",
        subprotocols=["pulsantiera", server.TOKEN],
        headers={"origin": server.ORIGINE},
    )


@pytest.fixture
def dita():
    mandati = []
    # Un monitor sopra e a destra di quello principale: le coordinate possono essere negative.
    return Tocco((100, -768, 1360, 768), mandati.append), mandati


def test_un_dito_tocca_trascina_e_si_alza(dita):
    tocco, mandati = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[0, MUOVE, SCALA, SCALA]])
    tocco.gestisci([[0, SU, SCALA, SCALA]])
    assert mandati == [
        [(0, PREMUTO, 100, -768)],
        [(0, AGGIORNATO, 1459, -1)],
        [(0, AGGIORNATO, 1459, -1)],  # prima di alzarsi conferma dov'è
        [(0, ALZATO, 1459, -1)],
    ]
    tocco.mantieni()
    assert len(mandati) == 4  # nessun dito rimasto


def test_alzarsi_altrove_passa_prima_di_la(dita):
    tocco, mandati = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[0, SU, SCALA, 0]])
    assert mandati[1:] == [[(0, AGGIORNATO, 1459, -768)], [(0, ALZATO, 1459, -768)]]


def test_due_dita_restano_insieme(dita):
    tocco, mandati = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[1, GIU, SCALA, 0]])
    assert [(n, segni) for n, segni, *_ in mandati[-1]] == [(0, AGGIORNATO), (1, PREMUTO)]
    tocco.gestisci([[0, SU, 0, 0]])
    assert [(n, segni) for n, segni, *_ in mandati[-1]] == [(0, ALZATO), (1, AGGIORNATO)]


def test_quando_il_telefono_sparisce_le_dita_si_alzano(dita):
    tocco, mandati = dita
    tocco.gestisci([[3, GIU, 0, 0]])
    tocco.rilascia()
    assert mandati[-1] == [(3, ANNULLATO, 100, -768)]
    tocco.rilascia()
    assert len(mandati) == 2


@pytest.mark.parametrize(
    "voci",
    [
        None,
        "tocca",
        [[0, GIU, -1, 0]],
        [[0, GIU, SCALA + 1, 0]],
        [[10, GIU, 0, 0]],
        [[0, MUOVE, 0, 0]],
        [[0, SU, 0, 0]],
        [[0, ANNULLA, 0, 0]],
        [[0, 7, 0, 0]],
        [[0.0, GIU, 0, 0]],
        [[0, GIU, 0]],
    ],
)
def test_voci_non_valide_non_fanno_nulla(dita, voci):
    tocco, mandati = dita
    tocco.gestisci(voci)
    assert mandati == []


@pytest.mark.parametrize(
    "token, headers",
    [("sbagliato", {"origin": server.ORIGINE}), (None, {"origin": "https://sito-esterno.example"}), (None, {})],
)
def test_lo_schermo_si_apre_solo_con_token_e_origine(token, headers):
    client = TestClient(server.app, base_url=server.ORIGINE)
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            f"ws://{server.HOST}:{server.PORTA}/schermo",
            subprotocols=["pulsantiera", token or server.TOKEN],
            headers=dict(headers),
        ) as ws:
            ws.receive_json()


def test_se_la_cattura_si_rompe_il_telefono_lo_sa(monkeypatch):
    def rotta(riquadro):
        raise OSError("niente foto")

    monkeypatch.setattr(schermo, "monitor_collegati", lambda: {"uno": (0, 0, 64, 64), "due": (64, 0, 64, 64)})
    monkeypatch.setattr(schermo, "Sorgente", rotta)
    with apri("/schermo") as ws:
        assert "avviso" in ws.receive_json()


@pytest.mark.parametrize(
    "indirizzo, atteso",
    [("/schermo", [20, 20]), ("/schermo?quale=1", [10, 10]), ("/schermo?quale=2", [20, 20]),
     ("/schermo?quale=3", None), ("/schermo?quale=0", [20, 20]), ("/schermo?quale=x", [20, 20])],
)  # fmt: skip
def test_si_sceglie_lo_schermo(monkeypatch, indirizzo, atteso):
    class Ferma:
        def __init__(self, riquadro): pass
        def fotogramma(self): return None
        def chiudi(self): pass

    monkeypatch.setattr(schermo, "monitor_collegati", lambda: {"uno": (0, 0, 10, 10), "due": (10, 0, 20, 20)})
    monkeypatch.setattr(schermo, "Sorgente", Ferma)
    with apri(indirizzo) as ws:
        risposta = ws.receive_json()
        assert risposta.get("schermo") == atteso
        assert ("avviso" in risposta) is (atteso is None)


def test_il_primo_schermo_e_il_principale():
    monitor = list(schermo.monitor_collegati().values())
    assert monitor and monitor[0][:2] == (0, 0)  # il principale sta sempre lì
    assert all(larghezza % 2 == altezza % 2 == 0 for _, _, larghezza, altezza in monitor)


def test_lo_schermo_aggiuntivo_e_l_ultimo_anche_da_spento(monkeypatch):
    attesi = [("uno", "copia"), ("due", "copia"), ("virtuale", "aggiuntivo")]
    attaccati = {"uno": (0, 0, 10, 10), "due": (10, 0, 10, 10)}
    monkeypatch.setattr(schermo, "monitor_collegati", lambda: attaccati)
    monkeypatch.setattr(schermo_virtuale, "nome", lambda: "virtuale")
    assert list(schermo.schermi().items()) == attesi
    attaccati = {"uno": (0, 0, 10, 10), "virtuale": (10, 0, 10, 10), "due": (20, 0, 10, 10)}
    assert list(schermo.schermi().items()) == attesi


@solo_windows
def test_lo_schermo_virtuale_si_accende_solo_mentre_si_guarda(monkeypatch):
    fatti = []
    monkeypatch.setattr(schermo_virtuale, "RESTA", 0.05)
    monkeypatch.setattr(schermo_virtuale, "accendi", lambda: fatti.append("acceso") or "virtuale")
    monkeypatch.setattr(schermo_virtuale, "spegni", lambda: fatti.append("spento"))

    async def prova():
        async with schermo_virtuale.acceso() as nome:
            assert nome == "virtuale"
            await asyncio.sleep(0.15)
            assert fatti == ["acceso"]
        async with schermo_virtuale.acceso():  # torna subito: non deve spegnersi sotto gli occhi
            await asyncio.sleep(0.15)
            assert fatti == ["acceso"] * 2
        await asyncio.sleep(0.2)
        assert fatti == ["acceso"] * 2 + ["spento"]

    asyncio.run(prova())


@solo_windows
def test_chi_torna_mentre_si_spegne_lo_ritrova_acceso(monkeypatch):
    stato = {"acceso": False}
    monkeypatch.setattr(schermo_virtuale, "RESTA", 0.05)

    def accendi():
        stato["acceso"] = True
        return "virtuale"

    def spegni():
        time.sleep(0.2)  # Windows ci mette un po'
        stato["acceso"] = False

    monkeypatch.setattr(schermo_virtuale, "accendi", accendi)
    monkeypatch.setattr(schermo_virtuale, "spegni", spegni)

    async def prova():
        async with schermo_virtuale.acceso():
            pass
        await asyncio.sleep(0.12)  # lo spegnimento è cominciato
        async with schermo_virtuale.acceso():
            assert stato["acceso"]
            await asyncio.sleep(0.2)
            assert stato["acceso"]

    asyncio.run(prova())


@solo_windows
def test_se_lo_schermo_virtuale_non_parte_il_telefono_lo_sa(monkeypatch):
    def guasto():
        raise OSError("no")

    monkeypatch.setattr(schermo, "monitor_collegati", lambda: {"uno": (0, 0, 10, 10)})
    monkeypatch.setattr(schermo_virtuale, "nome", lambda: "virtuale")
    monkeypatch.setattr(schermo_virtuale, "accendi", guasto)
    with apri("/schermo?quale=2") as ws:
        assert "accendere" in ws.receive_json()["avviso"]


@solo_windows
@pytest.mark.parametrize("stato", [0x1 | 0x4, 0, None])
def test_non_stacca_il_principale_ne_cio_che_e_gia_staccato(monkeypatch, stato):
    monkeypatch.setattr(schermo_virtuale, "_cerca", lambda: None if stato is None else ("virtuale", stato))
    monkeypatch.setattr(schermo_virtuale, "_applica", lambda *a: pytest.fail("non doveva toccare gli schermi"))
    schermo_virtuale.spegni()


@solo_windows
def test_lo_schermo_virtuale_torna_dove_l_utente_l_aveva_messo(monkeypatch, tmp_path):
    fatti, monitor = [], {"uno": (0, 0, 100, 100), "due": (50, -80, 90, 80)}
    monkeypatch.setattr(schermo_virtuale, "FILE_POSIZIONE", tmp_path / "schermo.json")
    monkeypatch.setattr(schermo_virtuale, "monitor_collegati", lambda: monitor)

    def applica(quale, x, y, larghezza, altezza):
        fatti.append((x, y, larghezza, altezza))
        monitor.pop(quale, None)
        if larghezza:
            monitor[quale] = (x, y, larghezza, altezza)

    monkeypatch.setattr(schermo_virtuale, "_applica", applica)
    monkeypatch.setattr(schermo_virtuale, "_cerca", lambda: ("virtuale", int("virtuale" in monitor)))
    schermo_virtuale.accendi()
    assert fatti.pop() == (140, 0, 1920, 1080)  # la prima volta a destra di tutti
    monitor["virtuale"] = (-1920, 10, 1920, 1080)  # l'utente lo sposta a sinistra
    schermo_virtuale.spegni()
    assert fatti.pop() == (0, 0, 0, 0)
    schermo_virtuale.accendi()
    assert fatti.pop() == (-1920, 10, 1920, 1080)


def test_se_lo_schermo_cambia_si_chiude_e_lo_dice(monkeypatch):
    class Ferma:
        def __init__(self, riquadro): pass
        def fotogramma(self): return None
        def chiudi(self): pass

    monitor = {"uno": (0, 0, 10, 10)}
    monkeypatch.setattr(schermo, "monitor_collegati", lambda: dict(monitor))
    monkeypatch.setattr(schermo, "Sorgente", Ferma)
    with apri("/schermo?quale=1") as ws:
        assert ws.receive_json() == {"schermo": [10, 10]}
        monitor["uno"] = (0, 0, 20, 10)
        assert "cambiati" in ws.receive_json()["avviso"]


def test_il_primo_dito_libera_dalle_finestre_protette(monkeypatch):
    """Si guarda solo quando si appoggia il primo dito: a ogni movimento sarebbe troppo."""
    fatti = []
    monkeypatch.setattr(schermo.scrivania, "bloccato", lambda: bool(fatti.append("guarda")))
    monkeypatch.setattr(schermo, "inietta", lambda contatti: fatti.append("tocca"))

    class Finto:
        arrivi = iter(['{"tocchi":[[0,0,9,9]]}', '{"tocchi":[[0,1,99,99]]}', '{"tocchi":[[0,2,99,99]]}'])

        async def receive_text(self):
            try:
                return next(self.arrivi)
            except StopIteration:
                raise WebSocketDisconnect from None

    with pytest.raises(WebSocketDisconnect):
        asyncio.run(schermo.Sessione(Finto(), "uno", (0, 0, 100, 100)).ricevi())
    assert fatti[:2] == ["guarda", "tocca"] and fatti.count("guarda") == 1
