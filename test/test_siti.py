import io

import pytest
from PIL import Image

from pulsantiera import MAC, modifiche, siti
from pulsantiera.configurazione import ErroreConfig, da_testo
from pulsantiera.piattaforma import schede


@pytest.mark.parametrize("scritto, atteso", [
    ("paramountplus.com", "https://paramountplus.com"),
    ("  https://www.paramountplus.com/it/ ", "https://www.paramountplus.com/it/"),
    ("localhost:3000/prova", "https://localhost:3000/prova"),
    ("http://192.168.1.1", "http://192.168.1.1"),
])
def test_indirizzi_accettati(scritto, atteso):
    assert siti.normalizza(scritto) == atteso


@pytest.mark.parametrize("scritto", [
    "", None, 5, "ciao", "file:///C:/Windows/notepad.exe", "javascript:alert(1)", "C:/Windows/x.exe",
    "https://a.it --incognito", 'https://a.it/"x', "https://utente:segreta@a.it", "https://", "chrome://settings",
    "https://a.it:porta", "https://[abc", "--app=https://a.it", "https://a.it/\nx", "https://a.it/" + "x" * 2000,
])
def test_indirizzi_rifiutati(scritto):
    with pytest.raises(ValueError):
        siti.normalizza(scritto)
    with pytest.raises(ErroreConfig):
        da_testo(f"pagine: {{a: {{tasti: [{{id: x, sito: {scritto!r}}}]}}}}".replace("None", "null"))


@pytest.mark.parametrize("tasto, barra, uguale", [
    ("https://www.paramountplus.com/", "paramountplus.com/it/shows/video", True),
    ("https://paramountplus.com", "https://www.paramountplus.com", True),
    ("https://google.com", "mail.google.com/mail", True),
    ("https://www.youtube.com/feed/subscriptions", "youtube.com", False),
    ("https://www.youtube.com/feed/subscriptions", "youtube.com/feed/subscriptions", True),
    ("https://www.paramountplus.com/", "paramount plus", False),
    ("https://www.paramountplus.com/", "nonparamountplus.com", False),
    ("https://www.paramountplus.com/", "", False),
])
def test_stesso_sito(tasto, barra, uguale):
    assert siti.stesso(tasto, barra) is uguale


def test_tasto_creato_dal_telefono(tmp_path):
    percorso = tmp_path / "config.yaml"
    percorso.write_text("pagine:\n  a:\n    tasti:\n      - id: uno\n        scorciatoia: f1\n", encoding="utf-8")
    modifiche.applica(percorso, {"cosa": "crea", "pagina": "a", "nome": "Paramount+", "sito": "paramountplus.com"}, {})
    config = modifiche.applica(percorso, {"cosa": "crea", "pagina": "a", "sito": "https://www.raiplay.it/"}, {})
    assert config.tasti["paramount"].sito == "https://paramountplus.com"
    assert config.tasti["paramount"].icona is None  # mostra il suo logo
    assert config.tasti["raiplay"].nome == "Raiplay"
    with pytest.raises(ErroreConfig):
        modifiche.applica(percorso, {"cosa": "crea", "pagina": "a", "sito": "file:///C:/x"}, {})


@pytest.fixture
def chrome(monkeypatch):
    """Due finestre finte: la prima mostra Google, la seconda un articolo su Paramount."""
    if MAC:
        pytest.skip("le schede del Mac si provano in test_mac.py")
    mondo = {"attiva": {1: "g", 2: "art"}, "aperti": [], "davanti": [],
             "barra": {"g": "google.com", "art": "giornale.it/paramount", "p": "paramountplus.com/it", "h": "altro.it/x"}}
    titoli = {"g": ("Google", 1), "p": ("Halo | Paramount+", 1), "h": ("Halo", 1), "art": ("Paramount taglia", 2)}

    def leggi():
        schede._note.clear()
        schede._note.update({i: (i, f) for i, (_, f) in titoli.items()})
        return [schede._riga(i, t, f, mondo["attiva"][f] == i, False) for i, (t, f) in titoli.items()]

    monkeypatch.setattr(schede, "_leggi", leggi)
    monkeypatch.setattr(schede, "_barra", lambda f: mondo["barra"][mondo["attiva"][f]])
    monkeypatch.setattr(schede, "_seleziona", lambda e: mondo["attiva"].__setitem__(titoli[e][1], e))
    monkeypatch.setattr(schede.time, "sleep", lambda s: None)
    monkeypatch.setattr(schede.windows, "porta_davanti", lambda f: mondo["davanti"].append(f))
    monkeypatch.setattr(schede.os, "startfile", lambda p, arguments: mondo["aperti"].append(arguments))
    monkeypatch.setattr(schede.threading.Timer, "start", lambda s: None)
    monkeypatch.setattr(schede, "_aperti", {})
    return mondo


def test_va_alla_scheda_gia_aperta(chrome):
    schede.apri_sito("https://www.paramountplus.com/", "Paramount+")
    assert chrome["attiva"][1] == "p" and chrome["davanti"] == [1] and not chrome["aperti"]


def test_scheda_sbagliata_torna_dov_era(chrome):
    chrome["barra"]["p"] = "wikipedia.org/wiki/Paramount"
    schede.apri_sito("https://www.paramountplus.com/", "Paramount+")
    assert chrome["aperti"] == ["https://www.paramountplus.com/"]
    assert chrome["attiva"] == {1: "g", 2: "art"}


def test_ritrova_la_scheda_che_ha_cambiato_titolo(chrome):
    schede._aperti["https://streaming.it"] = ("h", "altro.it")
    schede.apri_sito("https://streaming.it", "Streaming")
    assert chrome["attiva"][1] == "h" and not chrome["aperti"]


def test_logo_scuro_su_bianco():
    uscita = io.BytesIO()
    nero = Image.new("RGBA", (64, 64))
    nero.paste((0, 0, 0, 255), (20, 20, 44, 44))
    nero.save(uscita, "PNG")
    logo = Image.open(io.BytesIO(siti._disegna(uscita.getvalue())))
    assert logo.getpixel((72, 20))[:3] == (255, 255, 255) and logo.getpixel((0, 0))[3] == 0
    with pytest.raises(ValueError):
        piccola = io.BytesIO()
        Image.new("RGB", (16, 16)).save(piccola, "PNG")
        siti._disegna(piccola.getvalue())
    with pytest.raises(OSError):  # EPS e simili farebbero partire un altro programma
        siti._disegna(b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 64 64\n")


@pytest.mark.parametrize("indirizzo", [
    "http://127.0.0.1:8765/", "http://localhost/", "http://192.168.1.1/x.png", "http://169.254.1.1/", "http://10.0.0.1/",
])
def test_i_loghi_non_si_cercano_nella_rete_di_casa(indirizzo):
    with pytest.raises(OSError):
        siti._scarica(indirizzo)
    with pytest.raises(OSError):  # nemmeno se è un sito vero a rimandare lì
        siti._Rimandi().redirect_request(None, None, 302, "", {}, indirizzo)
