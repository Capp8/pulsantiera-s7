import asyncio
import re

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from pulsantiera import MAC, server
from pulsantiera.azioni import Tasto, esegui
from pulsantiera.configurazione import Config, Pagina
from pulsantiera.piattaforma import scrivania

BUONA = {"origin": server.ORIGINE}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(server, "stati", {})
    monkeypatch.setattr(server, "config", None)
    server.usa(
        Config(
            (
                Pagina("uno", "Uno", (Tasto("bene", "Bene", "exit 0", mostra_esito=True),)),
                Pagina(
                    "due",
                    "Due",
                    (
                        Tasto("male", "Male", "echo si e rotto&& exit 3"),
                        Tasto("zitto", "Zitto", "exit 0"),
                    ),
                ),
            )
        )
    )
    # Senza "with" il ciclo di vita non parte, quindi i test non toccano adb.
    return TestClient(server.app, base_url=server.ORIGINE)


def apri(client, token=None, headers=BUONA, dove="/ws"):
    token = server.TOKEN if token is None else token
    return client.websocket_connect(
        f"ws://{server.HOST}:{server.PORTA}{dove}",
        subprotocols=["pulsantiera", token],
        headers=dict(headers),  # il client di test vi aggiunge il token
    )


@pytest.mark.parametrize(
    "token, headers",
    [
        ("sbagliato", BUONA),
        ("", BUONA),
        (None, {"origin": "https://sito-esterno.example"}),
        (None, {}),
    ],
)
def test_ws_rifiuta_token_o_origine_sbagliati(client, token, headers):
    with pytest.raises(WebSocketDisconnect):
        with apri(client, token, headers):
            pass


def test_host_esterno_rifiutato(client):
    assert client.get("/", headers={"host": "sito-esterno.example"}).status_code == 400


def test_pagina_con_token_e_senza_cornici(client):
    risposta = client.get("/")
    assert server.TOKEN in risposta.text
    assert "frame-ancestors 'none'" in risposta.headers["content-security-policy"]


@pytest.mark.parametrize(
    "id_, atteso", [("bene", "ok"), ("male", "errore"), ("zitto", "fermo")]
)
def test_tocco_ed_esito(client, id_, atteso):
    with apri(client) as ws:
        pagine = ws.receive_json()["pagine"]
        assert [[t["id"] for t in p["tasti"]] for p in pagine] == [["bene"], ["male", "zitto"]]
        assert "exit" not in str(pagine)  # i comandi non escono dal PC
        ws.send_json({"premuto": id_})
        assert ws.receive_json()["stato"] == "in_corso"
        fine = ws.receive_json()
        assert (fine["id"], fine["stato"]) == (id_, atteso)
        if atteso == "errore":
            assert fine["dettaglio"] == "si e rotto"


def test_eco_dice_che_il_canale_e_vivo(client):
    with apri(client) as ws:
        assert ws.receive_json()["eco"] is True
        ws.send_json({"eco": True})
        assert ws.receive_json() == {"tipo": "eco"}


def test_messaggi_non_validi_ignorati(client):
    with apri(client) as ws:
        ws.receive_json()
        ws.send_text("non json")
        ws.send_json(["bene"])
        ws.send_json({"premuto": "calc.exe"})
        ws.send_json({"premuto": ["bene"]})
        ws.send_json({"premuto": "bene"})
        # Il primo stato che arriva è quello del solo messaggio valido.
        assert ws.receive_json()["id"] == "bene"
        assert ws.receive_json()["stato"] == "ok"


def test_timeout_chiude_il_comando():
    riuscito, dettaglio = esegui(Tasto("x", "X", "sleep 30 | cat" if MAC else "ping -n 30 127.0.0.1", timeout=1))
    assert not riuscito
    assert "interrotto" in dettaglio


def test_cartella_inesistente():
    riuscito, _ = esegui(Tasto("x", "X", "exit 0", cartella="C:/non/esiste"))
    assert not riuscito


def test_interruttore_mostra_lo_stato_vero(client, monkeypatch):
    acceso = {"microfono": True}
    monkeypatch.setattr(server.interruttori, "acceso", lambda nome: acceso[nome])
    monkeypatch.setattr(
        server.interruttori, "commuta", lambda nome: acceso.update({nome: not acceso[nome]})
    )
    server.usa(
        Config((Pagina("p", "P", (Tasto("mic", "Mic", interruttore="microfono", icona="microfono"),)),))
    )
    with apri(client) as ws:
        ws.receive_json()
        for atteso in ("spento", "acceso"):
            ws.send_json({"premuto": "mic"})
            assert [ws.receive_json()["stato"] for _ in range(3)] == ["in_corso", "fermo", atteso]


def test_volumi_accettano_solo_valori_validi(client, monkeypatch):
    chiamate = []
    monkeypatch.setattr(server.audio, "imposta_volume", lambda *a: chiamate.append(a))
    monkeypatch.setattr(server.audio, "cambia_muto", lambda *a: chiamate.append(a))
    with apri(client) as ws:
        ws.receive_json()
        for livello in (-1, 101, True, "50", 5.5, None):
            ws.send_json({"volume": "x", "livello": livello})
        ws.send_json({"volume": ["x"], "livello": 5})
        ws.send_json({"volume": "x", "livello": 40})
        ws.send_json({"volume": "x", "muto": True})
        ws.send_json({"premuto": "bene"})
        ws.receive_json()
    assert chiamate == [("x", 40), ("x",)]


def test_il_volume_a_tutto_schermo(client, monkeypatch):
    chiamate = []
    monkeypatch.setattr(server.audio, "regola_audio", lambda passo: chiamate.append(passo) or (40 + passo, False))
    server.usa(Config((Pagina("p", "P", (Tasto("a", "Audio", interruttore="audio"), Tasto("b", "B", "exit 0"))),)))
    with apri(client) as ws:
        assert [t["volume"] for t in ws.receive_json()["pagine"][0]["tasti"]] == [True, False]
        for passo in (11, -11, True, "5", 5.5, None):
            ws.send_json({"alza": passo})
        for passo in (0, 5, -5):
            ws.send_json({"alza": passo})
            assert ws.receive_json() == {"tipo": "volume", "livello": 40 + passo, "muto": False}
        monkeypatch.setattr(server.audio, "regola_audio", lambda _: None)  # per esempio un monitor HDMI
        ws.send_json({"alza": 5})
        assert ws.receive_json() == {"tipo": "volume", "livello": None, "muto": False}
    assert chiamate == [0, 5, -5]


def test_file_e_loghi_solo_dall_elenco(client):
    assert client.get("/pagina/stile.css").status_code == 200
    assert client.get("/pagina/index.html").status_code == 404
    assert client.get("/pagina/..%2Fserver.py").status_code == 404
    assert client.get("/logo/indovinato").status_code == 404


@pytest.mark.parametrize("dati, attesa", [
    ({"gradi": 31.5, "livello": 80}, (31.5, 80)),
    ({"gradi": "31", "livello": 80}, None),
    ({"gradi": 31, "livello": 180}, None),
    ({"gradi": float("nan"), "livello": 80}, None),
    ("x", None),
])
def test_batteria_controllata(monkeypatch, dati, attesa):
    monkeypatch.setattr(server.telefono, "batteria", None)
    server.segna_batteria(dati)
    assert server.telefono.batteria == attesa


def test_la_pagina_carica_solo_i_suoi_file(client):
    politica = client.get("/").headers["content-security-policy"]
    assert "default-src 'none'" in politica and "script-src 'self'" in politica


def test_i_dati_vanno_solo_a_chi_li_guarda(client, monkeypatch):
    letti = []
    monkeypatch.setitem(server.letture, "volumi", [])
    monkeypatch.setattr(server.audio, "leggi_volumi", lambda: letti.append(1) or [{"id": "x"}])
    server.usa(Config((Pagina("v", "V", tipo="volumi"), Pagina("p", "P", (Tasto("bene", "B", "exit 0"),)))))
    with apri(client) as ws:
        ws.receive_json()
        asyncio.run(server.aggiorna_volumi())
        assert not letti  # nessuno guarda i volumi: il PC non li legge nemmeno
        ws.send_json({"vedo": "volumi"})
        assert ws.receive_json() == {"tipo": "volumi", "righe": [{"id": "x"}]}
        ws.send_json({"vedo": ""})  # schermo spento
        ws.send_json({"vedo": ["volumi"]})  # non valido: vale come niente
        ws.send_json({"premuto": "bene"})
        while ws.receive_json()["tipo"] != "stato":
            pass
        assert server.chi_guarda("volumi") == []
    assert not server.guardano


def test_i_file_della_pagina_si_conservano_finche_non_cambiano(client):
    pagina = client.get("/").text
    indirizzi = re.findall(r'"(/pagina/[^"]+)"', pagina)
    assert len(indirizzi) == len(server.FILE_PAGINA)
    for indirizzo in indirizzi:
        assert "immutable" in client.get(indirizzo).headers["cache-control"]
    assert client.get("/pagina/base.js?v=vecchia").headers["cache-control"] == "no-store"
    assert client.get("/").headers["cache-control"] == "no-store"  # contiene il token


def test_schermi_del_pc_disattivabili(client, monkeypatch):
    async def servi(ws, quale):
        await ws.send_json({"schermo": [1, 1]})

    monkeypatch.setattr(server.schermo, "servi", servi)
    for acceso, atteso in ((True, "schermo"), (False, "avviso")):
        server.usa(Config((), schermi_pc=acceso))
        with apri(client, dove="/schermo") as ws:
            assert list(ws.receive_json()) == [atteso]


def test_il_telefono_sa_quali_schermi_sono_copie(client, monkeypatch):
    uno, due = {"uno": "copia"}, {"uno": "copia", "virtuale": "aggiuntivo"}
    monkeypatch.setattr(server.schermo, "schermi", lambda: trovati)
    for acceso, trovati, attesi in ((True, uno, ["copia"]), (True, due, ["copia", "aggiuntivo"]), (False, due, [])):
        server.usa(Config((), schermi_pc=acceso))
        asyncio.run(server.aggiorna_info())
        assert server.messaggio_pagine()["info"]["schermi"] == attesi


def test_scorciatoia_davanti_a_una_finestra_protetta(monkeypatch):
    premute = []
    monkeypatch.setattr(scrivania, "premi_scorciatoia", premute.append)
    monkeypatch.setattr(scrivania, "bloccato", lambda: True)
    riuscito, dettaglio = esegui(Tasto("x", "X", scorciatoia="a"))
    assert (riuscito, dettaglio) == (False, scrivania.AVVISO[0])
    assert not premute
    monkeypatch.setattr(scrivania, "bloccato", lambda: False)
    assert esegui(Tasto("x", "X", scorciatoia="a")) == (True, "")
    assert len(premute) == 1
