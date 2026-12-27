"""I testi ci sono tutti in tutte e due le lingue, e la scelta fatta dal telefono arriva dappertutto."""

import re
import xml.etree.ElementTree as ET

import pytest
import yaml

from pulsantiera import lingua, modifiche, server, sistema
from pulsantiera.configurazione import ICONE, ErroreConfig, carica
from pulsantiera.letture import gb

TESTO = r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*\""""
RADICE = server.CARTELLA.parents[1]


def js(nome: str) -> str:
    return (server.CARTELLA / nome).read_text(encoding="utf-8")


def pulito(testo: str) -> str:
    return re.sub(r"\\(.)", r"\1", testo[1:-1])


@pytest.fixture(scope="module")
def inglese() -> dict[str, str]:
    coppie = re.findall(rf"({TESTO}):\s*({TESTO})", js("inglese.js"))
    testi = [pulito(a) for a, _ in coppie]
    assert not {t for t in testi if testi.count(t) > 1}
    return {pulito(a): pulito(b) for a, b in coppie}


@pytest.fixture
def in_inglese(monkeypatch):
    monkeypatch.setattr(lingua, "attuale", "en")


def test_ogni_testo_della_pagina_ha_l_inglese(inglese):
    usati = set()
    for nome in server.FILE_PAGINA:
        if nome.endswith(".js") and nome != "inglese.js":
            # Anche la scelta fra due testi: tr(uno ? 'a' : 'b').
            for dentro in re.findall(rf"\btr\(((?:{TESTO}|[^()'\"])*)", js(nome)):
                usati |= {pulito(t) for t in re.findall(TESTO, dentro)}
    guida = js("guida.js").split("function indicePagina")[0]
    guida = re.sub(r"/\*.*?\*/|icona: '\w+'|(?:indice|apri)Pagina\('\w+'\)", "", guida, flags=re.S)
    usati |= {pulito(t) for t in re.findall(TESTO, guida)} - {"", "use strict"}
    assert len(usati) > 200
    assert not usati - inglese.keys()


def test_nessuna_traduzione_vuota_o_con_valori_diversi(inglese):
    for italiano, tradotto in inglese.items():
        assert tradotto.strip(), italiano
        assert set(re.findall(r"\{\w+\}", italiano)) == set(re.findall(r"\{\w+\}", tradotto)), italiano


def test_anche_icone_e_colori_hanno_un_nome_inglese(inglese):
    colori = re.search(r"const COLORI = \{(.*?)\}", js("impostazioni.js"), re.S)[1]
    nomi = {i.replace("_", " ") for i in ICONE} | set(re.findall(r"(\w+):", colori))
    assert not nomi - inglese.keys()


def test_i_nomi_gia_pronti_hanno_l_inglese():
    nomi = {p["nome"] for p in [*modifiche.PRONTE.values(), *modifiche.PRONTE_MAC.values()] if "nome" in p}
    for esempio in ("config.esempio.yaml", "config.esempio.mac.yaml"):
        for pagina in yaml.safe_load((RADICE / esempio).read_text(encoding="utf-8"))["pagine"].values():
            nomi |= {pagina["nome"], *(t["nome"] for t in pagina.get("tasti", []) if "programma" not in t)}
    uguali = {"Audio", "Emoji", "Monitor", "Mouse", "RaiPlay", "Volume +", "Volume -"}
    assert nomi - lingua.NOMI.keys() == uguali


def test_le_stringhe_dell_app_sono_le_stesse_nelle_due_lingue():
    res = RADICE / "android" / "app" / "src" / "main" / "res"
    voci = [
        {s.get("name") for s in ET.parse(res / cartella / "testi.xml").getroot()} for cartella in ("values", "values-it")
    ]
    assert voci[0] == voci[1] and len(voci[0]) > 10


@pytest.mark.parametrize("prima", ["", "lingua:\n", "lingua: it\n"])
def test_la_lingua_scelta_dal_telefono_si_salva(tmp_path, prima):
    percorso = tmp_path / "config.yaml"
    percorso.write_text(f"# commento\n{prima}wifi: true\npagine:\n  a: {{tasti: [{{id: x, comando: a}}]}}\n", encoding="utf-8")
    assert carica(percorso).lingua == (prima[8:].strip() or None)
    assert modifiche.applica(percorso, {"cosa": "lingua", "lingua": "en"}, {}).lingua == "en"
    dopo = percorso.read_text(encoding="utf-8")
    assert dopo.startswith("# commento\n") and dopo.count("lingua: en") == 1 and "wifi: true" in dopo
    with pytest.raises(ErroreConfig, match="Lingua sconosciuta"):
        modifiche.applica(percorso, {"cosa": "lingua", "lingua": "fr"}, {})


def test_senza_scelta_vale_la_lingua_del_computer(monkeypatch):
    monkeypatch.setattr(lingua, "del_computer", lambda: "en")
    assert lingua.usa(None) and lingua.attuale == "en"
    assert lingua.usa("it") and not lingua.usa("it")


def test_nell_esempio_si_sceglie_senza_perdere_i_commenti(tmp_path):
    percorso = tmp_path / "config.yaml"
    esempio = (RADICE / "config.esempio.yaml").read_text(encoding="utf-8")
    percorso.write_text(esempio, encoding="utf-8")
    assert carica(percorso).lingua is None  # al primo avvio il telefono la chiede
    modifiche.applica(percorso, {"cosa": "lingua", "lingua": "en"}, {})
    assert percorso.read_text(encoding="utf-8") == esempio.replace("\nlingua:\n", "\nlingua: en\n")


def test_lingua_sbagliata_nel_file(tmp_path):
    percorso = tmp_path / "config.yaml"
    for sbagliata in ("fr", "[it]", "true"):
        percorso.write_text(f"lingua: {sbagliata}\npagine: {{a: {{tipo: volumi}}}}\n", encoding="utf-8")
        with pytest.raises(ErroreConfig, match="deve essere it o en"):
            carica(percorso)


def test_i_testi_del_pc_in_inglese(in_inglese, tmp_path):
    assert sistema.domanda("spegni").startswith("Shut down the ")
    assert sistema.domanda("schermo") is None
    assert gb(2**30 * 1.5) == "1.5"
    assert lingua.nome("Microfono") == "Microphone"
    assert lingua.nome("Il mio tasto") == "Il mio tasto"
    percorso = tmp_path / "config.yaml"
    percorso.write_text("pagine: {a: {tipo: boh}}", encoding="utf-8")
    with pytest.raises(ErroreConfig, match='page "a": unknown type "boh"'):
        carica(percorso)


def test_cambiando_lingua_il_telefono_riceve_i_testi_nuovi(monkeypatch, tmp_path):
    percorso = tmp_path / "config.yaml"
    pagine = "pagine:\n  p:\n    nome: Principale\n    tasti: [{id: m, nome: Microfono, comando: a}, {id: z, nome: Zitto, comando: a}]\n"
    percorso.write_text(pagine, encoding="utf-8")
    monkeypatch.setattr(server, "config", None)
    monkeypatch.setattr(server, "stati", {})
    monkeypatch.setattr(server, "letture", {"volumi": [1], "carichi": []})
    server.usa(carica(percorso))
    prima = server.messaggio_pagine()
    assert prima["lingua"] is None and prima["pagine"][0]["nome"] == "Principale"
    assert '<html lang="it"' in server.pagina().body.decode()
    server.usa(modifiche.applica(percorso, {"cosa": "lingua", "lingua": "en"}, {}))
    dopo = server.messaggio_pagine()
    assert dopo["lingua"] == "en" and dopo["pagine"][0]["nome"] == "Main"
    assert [t["nome"] for t in dopo["pagine"][0]["tasti"]] == ["Microphone", "Zitto"]
    assert '<html lang="en"' in server.pagina().body.decode()
    assert server.letture == {"volumi": [], "carichi": []}  # erano nella lingua di prima
    assert "Principale" in percorso.read_text(encoding="utf-8")
