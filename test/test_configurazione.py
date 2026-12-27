import time

import pytest

from pulsantiera import MAC, server
from pulsantiera.configurazione import ErroreConfig, carica
from pulsantiera.piattaforma import scrivania


def scrivi(cartella, tasti, coda=""):
    percorso = cartella / "config.yaml"
    percorso.write_text(f"pagine:\n  a:\n    tasti: [{tasti}]\n{coda}", encoding="utf-8")
    return percorso


ESEMPIO = server.FILE_CONFIG.with_name(server.ESEMPIO)


def test_config_di_esempio_valida():
    config = carica(ESEMPIO)
    assert len(config.tasti) == sum(len(p.tasti) for p in config.pagine)
    assert not config.wifi  # via Wi-Fi solo se lo si sceglie


def test_al_primo_avvio_si_parte_dall_esempio(tmp_path, monkeypatch):
    (tmp_path / server.ESEMPIO).write_bytes(ESEMPIO.read_bytes())
    monkeypatch.setattr(server, "FILE_CONFIG", tmp_path / "config.yaml")
    monkeypatch.setattr(scrivania, "privilegio_basso", lambda: False)  # su Mac chiederebbe il permesso
    monkeypatch.setattr(server.programmi, "installato", lambda _: True, raising=False)
    monkeypatch.setattr(server.socket, "socket", lambda: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):  # ci si ferma prima di aprire la porta
        server.avvia()
    assert (tmp_path / "config.yaml").read_bytes() == ESEMPIO.read_bytes()


@pytest.mark.parametrize(
    "tasti, messaggio",
    [
        ("", "nessun tasto"),
        ("{id: x}", "una sola azione"),
        ("{id: x, comando: a, scorciatoia: a}", "una sola azione"),
        ("{id: 'x y', comando: a}", "id mancante"),
        ("{comando: a}", "id mancante"),
        ("{id: x, comando: a, colore: blu}", "campo sconosciuto colore"),
        ("{id: x, comando: 3}", "deve essere un testo"),
        ("{id: x, scorciatoia: ctrl+boh}", 'tasto sconosciuto "boh"'),
        ("{id: x, scorciatoia: a, cartella: C:/}", "vale solo con comando"),
        ("{id: x, comando: a, timeout: true}", "numero di secondi"),
        ("{id: x, comando: a}, {id: x, comando: b}", "usato due volte"),
        (", ".join(f"{{id: t{n}, comando: a}}" for n in range(25)), "al massimo 24"),
        ("{id: x", "expected"),
    ],
)
def test_errori_spiegati(tmp_path, tasti, messaggio):
    with pytest.raises(ErroreConfig, match=messaggio):
        carica(scrivi(tmp_path, tasti))


def test_id_unico_fra_pagine(tmp_path):
    coda = "  b:\n    tasti: [{id: x, comando: b}]\n"
    with pytest.raises(ErroreConfig, match="usato due volte"):
        carica(scrivi(tmp_path, "{id: x, comando: a}", coda))


def test_ricarica_conserva_lo_stato(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "stati", {})
    monkeypatch.setattr(server, "config", None)
    server.usa(carica(scrivi(tmp_path, "{id: x, comando: a}, {id: y, comando: a}")))
    server.stati["x"] = {"stato": "ok", "dettaglio": "1 s"}
    server.usa(carica(scrivi(tmp_path, "{id: x, comando: a}, {id: z, comando: a}")))
    assert server.stati["x"]["stato"] == "ok"
    assert server.stati.keys() == {"x", "z"}


@pytest.mark.skipif(MAC, reason="usa le API di Windows")
def test_scorciatoia_arriva_a_windows():
    windows = scrivania
    if windows.privilegio_basso():
        pytest.skip("privilegio basso: usare uv run --isolated pytest")
    # F24 non esiste sulle tastiere comuni, quindi non disturba nessun programma.
    codici = windows.leggi_scorciatoia("f24")
    windows.user32.GetAsyncKeyState(codici[0])
    windows.premi_scorciatoia(codici)
    time.sleep(0.05)
    assert windows.user32.GetAsyncKeyState(codici[0]) & 1
