import threading
import time

import pytest
from fastapi.testclient import TestClient

from pulsantiera import server
from pulsantiera.claude import Claude
from pulsantiera.configurazione import Config, Pagina
from test_server import apri

DOMANDA = {
    "hook_event_name": "PreToolUse",
    "tool_name": "AskUserQuestion",
    "cwd": "D:/lavori/prova",
    "tool_input": {
        "questions": [
            {
                "question": "Quale colore?",
                "header": "Colore",
                "options": [{"label": "Blu", "description": "x"}, {"label": "Rosso", "description": "y"}],
                "multiSelect": False,
            }
        ]
    },
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "stati", {})
    monkeypatch.setattr(server, "config", None)
    monkeypatch.setattr(server, "assistente", Claude(tmp_path / "claude.json"))
    server.usa(Config((Pagina("c", "C", tipo="claude"),)))
    with _senza_ciclo() as c:
        yield c


class _senza_ciclo:
    """Un solo ciclo asyncio per WebSocket e richieste, senza far partire adb e sensori."""

    def __enter__(self):
        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def niente(_):
            yield

        self._vero = server.app.router.lifespan_context
        server.app.router.lifespan_context = niente
        self._client = TestClient(server.app, base_url=server.ORIGINE)
        return self._client.__enter__()

    def __exit__(self, *errore):
        self._client.__exit__(*errore)
        server.app.router.lifespan_context = self._vero


def chiama(client, evento, chiave=None):
    chiave = server.assistente.chiave if chiave is None else chiave
    return client.post("/claude", json=evento, headers={"x-pulsantiera": chiave})


def in_un_thread(client, evento):
    esito = {}
    thread = threading.Thread(target=lambda: esito.update(r=chiama(client, evento)))
    thread.start()
    return thread, esito


@pytest.mark.parametrize("chiave", ["", "sbagliata"])
def test_senza_chiave_non_si_entra(client, chiave):
    assert chiama(client, {"hook_event_name": "Stop"}, chiave).status_code == 403


def test_avvisi(client):
    with apri(client) as ws:
        ws.receive_json()
        chiama(client, {"hook_event_name": "Stop", "cwd": "D:/a/b", "last_assistant_message": "x" * 900})
        avviso = ws.receive_json()["avvisi"][0]
        assert (avviso["tipo"], avviso["progetto"], len(avviso["testo"])) == ("finito", "b", 600)
        evento = {"hook_event_name": "Notification", "notification_type": "permission_prompt", "message": "m"}
        assert chiama(client, evento).json() == {}  # un permesso si vede, non si approva
        assert ws.receive_json()["avvisi"][0]["tipo"] == "permesso"


@pytest.mark.parametrize("risposta, attesa", [(["Blu"], "Blu"), (["  verde acqua "], "verde acqua")])
def test_risposta_dal_telefono(client, risposta, attesa):
    with apri(client) as ws:
        ws.receive_json()
        thread, esito = in_un_thread(client, DOMANDA)
        domanda = ws.receive_json()["domanda"]
        assert domanda["domande"][0]["scelte"][1]["nome"] == "Rosso"
        for sbagliata in ([], [""], ["a", "b"], "Blu", [5]):
            ws.send_json({"claude": "rispondi", "id": domanda["id"], "risposte": sbagliata})
        ws.send_json({"claude": "rispondi", "id": domanda["id"], "risposte": risposta})
        assert ws.receive_json()["domanda"] is None
        thread.join(5)
    uscita = esito["r"].json()["hookSpecificOutput"]
    assert uscita["permissionDecision"] == "allow"
    assert uscita["updatedInput"] == {**DOMANDA["tool_input"], "answers": {"Quale colore?": attesa}}


def test_domanda_lasciata_al_pc(client):
    with apri(client) as ws:
        ws.receive_json()
        thread, esito = in_un_thread(client, DOMANDA)
        ws.send_json({"claude": "rispondi", "id": ws.receive_json()["domanda"]["id"]})
        thread.join(5)
    assert esito["r"].json() == {}


def test_senza_telefono_o_disattivata_non_si_aspetta(client):
    inizio = time.monotonic()
    assert chiama(client, DOMANDA).json() == {}
    with apri(client) as ws:
        ws.receive_json()
        ws.send_json({"claude": "attesa", "secondi": 0})
        assert ws.receive_json()["attesa"] == 0
        assert chiama(client, DOMANDA).json() == {}
    assert time.monotonic() - inizio < 3
