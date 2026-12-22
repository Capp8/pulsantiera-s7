import re
import struct

import pytest

from pulsantiera import server, temperature
from pulsantiera import telefono as modulo
from pulsantiera.configurazione import ICONE, ErroreConfig, carica
from pulsantiera.telefono import Telefono


def core_temp(gradi, massimo=95, fahrenheit=0, distanza=0) -> bytes:
    dati = bytearray(temperature.MISURA_CORE_TEMP)
    struct.pack_into("<I", dati, 1024, massimo)
    struct.pack_into("<2I", dati, 1536, len(gradi), 1)
    struct.pack_into(f"<{len(gradi)}f", dati, 1544, *gradi)
    dati[2584:2593] = b"CPU prova"
    dati[2684], dati[2685] = fahrenheit, distanza
    return bytes(dati)


@pytest.mark.parametrize(
    "dati",
    [core_temp([50, 60]), core_temp([122, 140], fahrenheit=1), core_temp([45, 35], distanza=1)],
)
def test_core_temp_sempre_in_celsius(dati):
    nome, gradi = temperature.leggi_core_temp(dati)
    assert nome == "CPU prova"
    assert gradi == pytest.approx([50, 60])


@pytest.mark.parametrize(
    "gradi, stato",
    [(None, "assente"), (69.4, "normale"), (70, "caldo"), (85, "critico")],
)
def test_soglie(gradi, stato):
    assert temperature.scheda("x", "cpu", gradi)["stato"] == stato


def test_icone_uguali_fra_pagina_e_configurazione():
    disegni = (server.CARTELLA / "icone.js").read_text(encoding="utf-8")
    assert set(re.findall(r"^  (\w+): \['#", disegni, re.M)) == ICONE


@pytest.mark.parametrize(
    "pagina, messaggio",
    [
        ("{tipo: boh}", "tipo sconosciuto"),
        ("{tipo: volumi, tasti: [{id: x, comando: a}]}", "non ha tasti"),
        ("{tasti: [{id: x, comando: a, icona: boh}]}", "icona sconosciuta"),
        ("{tasti: [{id: x, interruttore: luce}]}", "interruttore sconosciuto"),
    ],
)
def test_pagine_e_icone_controllate(tmp_path, pagina, messaggio):
    percorso = tmp_path / "config.yaml"
    percorso.write_text(f"pagine:\n  a: {pagina}\n", encoding="utf-8")
    with pytest.raises(ErroreConfig, match=messaggio):
        carica(percorso)


@pytest.fixture
def telefono(tmp_path, monkeypatch):
    """Un telefono finto: cavo sul comando, forward come nel server adb."""
    monkeypatch.setattr(modulo, "FILE_WIFI", tmp_path / "wifi.json")
    t = Telefono()
    t.adb, t.wifi = "adb", True
    t.cavi, t.aperte, t.scelti, t.chiamate = {"abc"}, {}, [], []

    def adb(*argomenti, scritto="", timeout=15):
        t.chiamate.append((*argomenti, scritto))
        if argomenti == ("devices",):
            return "List\n10.0.0.9:5555\tdevice\n" + "".join(f"{c}\tdevice\n" for c in t.cavi)
        if argomenti == ("forward", "--list"):
            return "".join(f"{c} {p} localabstract:pulsantiera\n" for p, c in t.aperte.items())
        assert argomenti[:2] == ("-s", "abc")
        if argomenti[2:4] == ("forward", "--remove"):
            del t.aperte[argomenti[4]]
        elif argomenti[2] == "forward":
            nuova = 6000 + len(t.scelti)
            t.aperte[f"tcp:{nuova}"] = "abc"
            return f"{nuova}\n"
        elif "broadcast" in scritto:
            return t.esito
        elif "addr" in argomenti:
            return "    inet 10.0.0.5/24 brd 10.0.0.255"
        return ""

    t.esito = "Broadcast completed: result=1"
    t._adb = adb
    t.quando_cambia(t.scelti.append)
    return t


def test_con_il_cavo_si_abbina_e_staccandolo_si_passa_al_wifi(telefono):
    telefono._collega()
    telefono._collega()
    assert telefono.scelti == [("127.0.0.1", 6000)] and telefono.via == "cavo"
    abbinamenti = [c for c in telefono.chiamate if telefono.chiave.hex() in " ".join(c)]
    assert len(abbinamenti) == 1
    # Mai fra gli argomenti: Android li scrive nei suoi log.
    assert telefono.chiave.hex() not in " ".join(abbinamenti[0][:-1])
    telefono.cavi, telefono.aperte = set(), {}  # staccando il cavo adb chiude le sue porte
    telefono._collega()
    assert telefono.scelti[-1] == ("10.0.0.5", modulo.PORTA_WIFI) and telefono.via == "Wi-Fi"
    telefono.cavi = {"abc"}
    telefono._collega()
    assert telefono.scelti[-1][0] == "127.0.0.1" and len(telefono.scelti) == 3
    assert Telefono().chiave == telefono.chiave  # la stessa anche dopo un riavvio


def test_senza_wifi_o_senza_app_non_ci_si_collega(telefono):
    telefono.esito = "Broadcast completed: result=0"  # app mancante o vecchia
    telefono._collega()
    assert telefono.scelti == []
    telefono.esito, telefono.wifi = "Broadcast completed: result=1", False
    telefono._collega()
    telefono.cavi = set()
    telefono._collega()
    assert telefono.scelti == [("127.0.0.1", 6000), None]
