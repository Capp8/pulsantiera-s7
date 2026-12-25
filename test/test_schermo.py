import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from pulsantiera import schermo, server
from pulsantiera.tocco import ANNULLA, GIU, MUOVE, SCALA, SU, Tocco

PREMUTO, AGGIORNATO, ALZATO, ANNULLATO = 0x10006, 0x20006, 0x40000, 0x48000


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

    monkeypatch.setattr(schermo, "secondo_monitor", lambda: (0, 0, 64, 64))
    monkeypatch.setattr(schermo, "Sorgente", rotta)
    client = TestClient(server.app, base_url=server.ORIGINE)
    with client.websocket_connect(
        f"ws://{server.HOST}:{server.PORTA}/schermo",
        subprotocols=["pulsantiera", server.TOKEN],
        headers={"origin": server.ORIGINE},
    ) as ws:
        assert "avviso" in ws.receive_json()


def test_senza_secondo_monitor_lo_dice(monkeypatch):
    monkeypatch.setattr(schermo, "secondo_monitor", lambda: None)
    client = TestClient(server.app, base_url=server.ORIGINE)
    with client.websocket_connect(
        f"ws://{server.HOST}:{server.PORTA}/schermo",
        subprotocols=["pulsantiera", server.TOKEN],
        headers={"origin": server.ORIGINE},
    ) as ws:
        assert "secondo monitor" in ws.receive_json()["avviso"]
