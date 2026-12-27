import pytest
from fastapi.testclient import TestClient

from pulsantiera import COMPUTER, MAC, azioni, server, sistema
from pulsantiera.azioni import Tasto
from pulsantiera.configurazione import Config, Pagina
from pulsantiera.piattaforma import energia, scrivania
from test_server import apri


@pytest.fixture
def chiamate(monkeypatch):
    """Registra ciò che arriverebbe al sistema, senza muovere niente sul PC."""
    fatte = []
    for nome in ("muovi_mouse", "rotella", "tasto_mouse", "premi_scorciatoia", "scrivi"):
        monkeypatch.setattr(scrivania, nome, lambda *a, nome=nome: fatte.append((nome, *a)))
    monkeypatch.setattr(scrivania, "finestra_protetta", lambda: False)
    monkeypatch.setattr(sistema, "esegui", lambda cosa: fatte.append(("sistema", cosa)))
    monkeypatch.setattr(server, "SECONDI_CONTO", 1)
    monkeypatch.setattr(server, "stati", {})
    monkeypatch.setattr(server, "config", None)
    return fatte


def client(*tipi):
    pagine = [Pagina(t, t, tipo=t) for t in tipi]
    pagine.append(Pagina("p", "P", (Tasto("off", "Spegni", sistema="spegni"), Tasto("bene", "Bene", "exit 0"))))
    server.usa(Config(tuple(pagine)))
    return TestClient(server.app, base_url=server.ORIGINE)


def manda(ws, *messaggi):
    """Manda i messaggi, poi un tasto innocuo: quando risponde sono stati letti tutti."""
    for m in messaggi:
        ws.send_json(m)
    ws.send_json({"premuto": "bene"})
    ricevuti = []
    while not (ricevuti and ricevuti[-1].get("id") == "bene" and ricevuti[-1]["stato"] == "fermo"):
        ricevuti.append(ws.receive_json())
    return ricevuti


def test_mouse_e_tastiera_validi(chiamate):
    with apri(client("trackpad")) as ws:
        ws.receive_json()
        manda(
            ws,
            {"mouse": "muovi", "x": 5, "y": -3},
            {"mouse": "rotella", "x": 0, "y": 120},
            {"mouse": "clic", "tasto": "destro"},
            {"testo": "è €"},
            {"tasto": "c", "con": ["ctrl"]},
            {"tasto": "win"},
        )
    assert chiamate == [
        ("muovi_mouse", 5, -3),
        ("rotella", 0, 120),
        ("tasto_mouse", "destro", True),
        ("tasto_mouse", "destro", False),
        ("scrivi", "è €"),
        ("premi_scorciatoia", scrivania.leggi_scorciatoia("ctrl+c")),
        ("premi_scorciatoia", scrivania.leggi_scorciatoia("win")),
    ]


def test_mouse_e_tastiera_non_validi(chiamate):
    with apri(client("tastiera")) as ws:
        ws.receive_json()
        manda(
            ws,
            {"mouse": "muovi", "x": 1e9, "y": 0},
            {"mouse": "muovi", "x": 99999, "y": 0},
            {"mouse": "muovi", "x": True, "y": 0},
            {"mouse": ["muovi"], "x": 1, "y": 1},
            {"mouse": "clic", "tasto": "boh"},
            {"mouse": "su", "tasto": "sinistro"},  # mai premuto
            {"testo": ""},
            {"testo": "x" * 5001},
            {"testo": 5},
            {"tasto": "calc.exe"},
            {"tasto": "c", "con": ["ctrl", "boh"]},
            {"tasto": "c", "con": "ctrl"},
        )
    assert chiamate == []


def test_senza_pagina_non_si_telecomanda(chiamate):
    with apri(client()) as ws:
        ws.receive_json()
        manda(ws, {"mouse": "clic", "tasto": "sinistro"}, {"testo": "ciao"}, {"tasto": "invio"})
    assert chiamate == []


def test_telefono_sparito_rilascia_il_mouse(chiamate):
    with apri(client("trackpad")) as ws:
        ws.receive_json()
        manda(ws, {"mouse": "giu", "tasto": "sinistro"})
    assert chiamate == [("tasto_mouse", "sinistro", True), ("tasto_mouse", "sinistro", False)]


def test_spegnere_chiede_conferma_e_si_annulla(chiamate):
    with apri(client()) as ws:
        tasti = ws.receive_json()["pagine"][0]["tasti"]
        assert tasti[0]["domanda"] == f"Spegnere il {COMPUTER}?"
        manda(ws, {"premuto": "off"}, {"premuto": "off", "confermato": "si"})
        assert chiamate == []  # senza un sì esplicito non succede nulla

        ws.send_json({"premuto": "off", "confermato": True})
        assert ws.receive_json() == {"tipo": "conto", "nome": "Spegni", "secondi": 1}
        ws.send_json({"annulla": True})
        assert ws.receive_json()["secondi"] == 0
        manda(ws)
        assert chiamate == []

        ws.send_json({"premuto": "off", "confermato": True})
        while ws.receive_json().get("stato") != "fermo":
            pass
    assert chiamate == [("sistema", "spegni")]


def test_spegnimento_senza_forzare(monkeypatch):
    comandi = []
    monkeypatch.setattr(energia.subprocess, "run", lambda c, **_: comandi.append(c[1:]))
    azioni.esegui(Tasto("a", "A", sistema="spegni"))
    azioni.esegui(Tasto("b", "B", sistema="riavvia"))
    if MAC:  # System Events chiede ai programmi di chiudersi: possono dire di no
        assert [c[-1].split()[-2:] for c in comandi] == [["shut", "down"], ["to", "restart"]]
        return
    # /f chiuderebbe i documenti non salvati, e un tempo > 0 lo sottintende.
    assert comandi == [["/s", "/t", "0"], ["/r", "/t", "0"]]
