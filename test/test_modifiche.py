from pathlib import Path

import pytest

from pulsantiera import MAC, modifiche
from pulsantiera.configurazione import ErroreConfig, carica
from pulsantiera.piattaforma import schede

FILE = """# testa
pagine:
  a:
    nome: A
    tasti:
      - id: uno
        nome: Uno
        comando: "exit 0" # nota di uno
      - id: due
        nome: Due
        scorciatoia: ctrl+c
  b:
    nome: B
    tasti:
      - id: tre
        nome: Tre
        scorciatoia: ctrl+v
  v:
    tipo: volumi
"""
PROGRAMMI = {"Chrome": {"nome": "Google Chrome", "programma": "shell:AppsFolder\\Chrome", "processo": "chrome.exe"}}


@pytest.fixture
def percorso(tmp_path):
    percorso = tmp_path / "config.yaml"
    percorso.write_text(FILE, encoding="utf-8")
    return percorso


def applica(percorso, **richiesta):
    return modifiche.applica(percorso, richiesta, PROGRAMMI)


def forma(config):
    return {
        p.id: [t.id if t.tasti is None else {t.id: [d.id for d in t.tasti]} for t in p.tasti]
        for p in config.pagine
    }


def test_ordine_delle_pagine(percorso):
    prima = forma(carica(percorso))
    config = applica(percorso, cosa="ordina_pagine", ids=["v", "b", "a"])
    assert [p.id for p in config.pagine] == [p.id for p in carica(percorso).pagine] == ["v", "b", "a"]
    assert forma(config) == prima  # cambiano posto le pagine, non quello che contengono
    testo = percorso.read_text(encoding="utf-8")
    assert testo.startswith("# testa") and 'comando: "exit 0" # nota di uno' in testo


def test_riordino_e_cartelle_restano_nel_file(percorso):
    applica(percorso, cosa="ordina", pagina="a", ids=["due", "uno"])
    applica(percorso, cosa="crea", pagina="a", nome="Giochi è")
    applica(percorso, cosa="sposta", id="uno", cartella="giochi_e")
    applica(percorso, cosa="crea", cartella="giochi_e", programma="Chrome")
    applica(percorso, cosa="crea", cartella="giochi_e", pronta="copia")
    applica(percorso, cosa="crea", pagina="b", nome="Copia", scorciatoia="ctrl+c", icona="copia")
    config = applica(percorso, cosa="ordina", cartella="giochi_e", ids=["copia", "uno", "google_chrome"])
    attesa = {"a": ["due", {"giochi_e": ["copia", "uno", "google_chrome"]}], "b": ["tre", "copia_2"], "v": []}
    assert forma(config) == forma(carica(percorso)) == attesa
    testo = percorso.read_text(encoding="utf-8")
    assert testo.startswith("# testa") and "# nota di uno" in testo
    assert config.tasti["google_chrome"].processo == "chrome.exe"


def test_nome_icona_ed_eliminazione(percorso):
    config = applica(percorso, cosa="cambia", id="due", nome="  Altro  nome ", icona="stella")
    assert (config.tasti["due"].nome, config.tasti["due"].icona) == ("Altro nome", "stella")
    assert forma(applica(percorso, cosa="elimina", id="uno"))["a"] == ["due"]
    assert "uno" in percorso.with_name("config.precedente.yaml").read_text(encoding="utf-8")


def test_un_pulsante_sopra_l_altro_crea_una_cartella(percorso):
    applica(percorso, cosa="crea", pagina="a", pronta="play")
    config = applica(percorso, cosa="raggruppa", id="uno", su="due")
    assert forma(config)["a"] == [{"cartella": ["due", "uno"]}, "play_pausa"]
    assert "# nota di uno" in percorso.read_text(encoding="utf-8")
    config = applica(percorso, cosa="crea", pagina="a", pronta="copia")
    config = applica(percorso, cosa="raggruppa", id="copia", su="play_pausa")
    assert forma(config)["a"] == [{"cartella": ["due", "uno"]}, {"cartella_2": ["play_pausa", "copia"]}]


def test_la_cartella_rimasta_vuota_sparisce(percorso):
    applica(percorso, cosa="raggruppa", id="uno", su="due")
    assert forma(applica(percorso, cosa="sposta", id="uno", pagina="a"))["a"] == [{"cartella": ["due"]}, "uno"]
    assert forma(applica(percorso, cosa="sposta", id="due", pagina="a"))["a"] == ["uno", "due"]
    applica(percorso, cosa="raggruppa", id="uno", su="due")
    applica(percorso, cosa="crea", pagina="a", pronta="play")
    applica(percorso, cosa="elimina", id="uno")
    assert forma(applica(percorso, cosa="elimina", id="due"))["a"] == ["play_pausa"]


@pytest.mark.parametrize(
    "richiesta",
    [
        {"cosa": "boh"},
        {"cosa": ["ordina"]},
        {"cosa": "ordina", "pagina": "a", "ids": ["uno"]},
        {"cosa": "ordina_pagine", "ids": ["a", "b"]},
        {"cosa": "ordina_pagine", "ids": ["a", "b", "v", "v"]},
        {"cosa": "ordina_pagine", "ids": ["a", "b", ["v"]]},
        {"cosa": "ordina_pagine", "ids": "abv"},
        {"cosa": "ordina", "pagina": "a", "ids": ["uno", "tre"]},
        {"cosa": "sposta", "id": "zzz", "pagina": "b"},
        {"cosa": "sposta", "id": "uno", "pagina": "v"},
        {"cosa": "sposta", "id": "uno", "cartella": "due"},
        {"cosa": "sposta", "id": "tre", "pagina": "a"},  # la pagina b resterebbe vuota
        {"cosa": "crea", "pagina": "a", "programma": "C:/Windows/System32/cmd.exe"},
        {"cosa": "crea", "pagina": "a", "programma": ["Chrome"]},
        {"cosa": "crea", "pagina": "a", "pronta": "boh"},
        {"cosa": "crea", "pagina": "a", "nome": "x", "scorciatoia": "ctrl+boh"},
        {"cosa": "crea", "pagina": "a", "nome": ""},
        {"cosa": "crea", "pagina": "a", "nome": "x", "icona": "boh"},
        {"cosa": "cambia", "id": "due", "nome": "x" * 41},
        {"cosa": "raggruppa", "id": "uno", "su": "uno"},
        {"cosa": "raggruppa", "id": "uno", "su": "zzz"},
        {"cosa": "raggruppa", "id": "uno"},
        {"cosa": "raggruppa", "id": "tre", "su": "uno"},  # la pagina b resterebbe vuota
    ],
)
def test_richieste_sbagliate_non_toccano_il_file(percorso, richiesta):
    with pytest.raises(ErroreConfig):
        modifiche.applica(percorso, richiesta, PROGRAMMI)
    assert percorso.read_text(encoding="utf-8") == FILE


def test_dal_telefono_niente_comandi_liberi(percorso):
    config = applica(percorso, cosa="crea", pagina="a", nome="x", comando="del /q *", scorciatoia="a")
    assert config.tasti["x"].comando is None
    assert "del /q" not in percorso.read_text(encoding="utf-8")


def test_azioni_pronte_tutte_valide(percorso):
    for i, id_ in enumerate(modifiche.PRONTE):
        if i % 20 == 0:
            percorso.write_text(FILE, encoding="utf-8")
        applica(percorso, cosa="crea", pagina="a", pronta=id_)


def test_i_programmi_che_mancano_restano_fuori_dall_esempio():
    esempio = (Path(__file__).parents[1] / "config.esempio.mac.yaml").read_text(encoding="utf-8")
    assert modifiche.solo_presenti(esempio, lambda _: True) == esempio
    senza = modifiche.solo_presenti(esempio, lambda programma: programma not in ("Blender", "Telegram"))
    tolte = set(esempio.splitlines()) - set(senza.splitlines())
    assert tolte == {
        f"{spazi}{riga}"
        for nome in ("Blender", "Telegram")
        for spazi, riga in (("      - ", f"id: {nome.lower()}"), (" " * 8, f"nome: {nome}"), (" " * 8, f"programma: {nome}"))
    }


def test_file_rotto_sul_pc_non_viene_sovrascritto(percorso):
    percorso.write_text("pagine: [", encoding="utf-8")
    with pytest.raises(ErroreConfig):
        applica(percorso, cosa="elimina", id="uno")
    assert percorso.read_text(encoding="utf-8") == "pagine: ["


@pytest.mark.skipif(MAC, reason="sul Mac i titoli arrivano già puliti")
@pytest.mark.parametrize(
    "grezzo, atteso",
    [
        ("Posta - Gmail - Utilizzo memoria: 120 MB", ("Posta - Gmail", False)),
        ("Brano - YouTube - Riproduzione audio in corso", ("Brano - YouTube", True)),
        ("", ("Senza titolo", False)),
    ],
)
def test_titoli_delle_schede(grezzo, atteso):
    assert schede.pulisci(grezzo) == atteso
