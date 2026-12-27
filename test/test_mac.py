"""Le parti che esistono solo su macOS. Niente qui muove il mouse o scrive sul Mac di chi le lancia."""

import pytest

from pulsantiera import MAC

if not MAC:
    pytest.skip("solo su macOS", allow_module_level=True)

import Quartz
from pulsantiera import h264_mac, interruttori, loghi_mac, mac, modifiche, sensori_mac, siti
from pulsantiera.piattaforma import audio, carichi, energia, programmi, schede, temperature
from pulsantiera.tocco import GIU, MUOVE, SCALA, SU, Tocco
from pulsantiera.tocco_mac import LUNGO, Mano


@pytest.fixture
def eventi(monkeypatch):
    """Gli eventi che arriverebbero a macOS."""
    mandati = []
    monkeypatch.setattr(mac, "_invia", mandati.append)
    monkeypatch.setattr(mac, "_premuti", [])
    monkeypatch.setattr(mac, "_clic", ("", 0.0, (0.0, 0.0), 0))
    monkeypatch.setattr(mac, "_punto", (100, 100))
    monkeypatch.setattr(mac, "_messo", float("inf"))
    return mandati


# --- Tastiera ---


def test_una_scorciatoia_tiene_giu_i_tasti_speciali(eventi):
    mac.premi_scorciatoia(mac.leggi_scorciatoia("cmd+shift+s"))
    codici = [Quartz.CGEventGetIntegerValueField(e, Quartz.kCGKeyboardEventKeycode) for e in eventi]
    comando, maiuscole, s = mac.leggi_scorciatoia("cmd+shift+s")
    assert codici == [comando, maiuscole, s, s, maiuscole, comando]
    insieme = Quartz.kCGEventFlagMaskCommand | Quartz.kCGEventFlagMaskShift
    segni = [Quartz.CGEventGetFlags(e) & insieme for e in eventi]
    assert segni[2] == segni[3] == insieme and segni[-1] == 0


def test_frecce_e_tasti_multimediali(eventi):
    mac.premi_scorciatoia(mac.leggi_scorciatoia("ctrl+su"))
    assert Quartz.CGEventGetFlags(eventi[1]) & Quartz.kCGEventFlagMaskSecondaryFn  # senza, Mission Control non parte
    del eventi[:]
    for nome in ("play", "volume_su", "muto", "successivo"):
        mac.premi_scorciatoia(mac.leggi_scorciatoia(nome))
    assert len(eventi) == 8 and None not in eventi


def test_i_nomi_di_windows_valgono_anche_sul_mac():
    assert mac.leggi_scorciatoia("win+c") == mac.leggi_scorciatoia("cmd+c")
    assert mac.codici_tasto("invio") and mac.codici_tasto("a") == mac.leggi_scorciatoia("a")
    assert mac.codici_tasto("calc.exe") is None and mac.codici_tasto("漢") is None


def test_il_testo_si_divide_senza_perdere_nulla(eventi):
    testo = "Perché no? " * 5 + "😀" * 15 + "\r\nfine\t."
    pezzi = mac.pezzi(testo)
    assert "".join(pezzi) == testo.replace("\r\n", "\n")
    assert all(len(p.encode("utf-16-le")) // 2 <= mac.PEZZO for p in pezzi)
    assert "\n" in pezzi and "\t" in pezzi
    mac.scrivi("è €😀")
    lungo, scritto = Quartz.CGEventKeyboardGetUnicodeString(eventi[0], 20, None, None)
    assert (lungo, scritto) == (5, "è €😀")


# --- Mouse ---


def test_il_cursore_non_esce_dagli_schermi():
    due = [(0, 0, 100, 100), (100, -50, 200, 200)]
    assert mac.entro((90, 50), (150, 50), due) == (150, 50)
    assert mac.entro((90, 50), (90, 400), due) == (90, 99)
    assert mac.entro((250, 0), (999, -999), due) == (299, -50)


def test_due_clic_vicini_sono_un_doppio_clic(eventi):
    for _ in range(2):
        mac.tasto_mouse("sinistro", True)
        mac.tasto_mouse("sinistro", False)
    mac.tasto_mouse("destro", True)
    stati = [Quartz.CGEventGetIntegerValueField(e, Quartz.kCGMouseEventClickState) for e in eventi]
    assert stati == [1, 1, 2, 2, 1]


def test_con_il_tasto_giu_si_trascina(eventi):
    mac.muovi_a(10, 10)
    mac.tasto_mouse("sinistro", True)
    mac.muovi_a(20, 10)
    tipi = [Quartz.CGEventGetType(e) for e in eventi]
    assert tipi == [Quartz.kCGEventMouseMoved, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseDragged]


def test_la_rotella_non_perde_i_decimali(eventi, monkeypatch):
    monkeypatch.setattr(mac, "_resto", [0.0, 0.0])
    for _ in range(12):
        mac.rotella(0, 10)
    campo = Quartz.kCGScrollWheelEventPointDeltaAxis1
    assert sum(Quartz.CGEventGetIntegerValueField(e, campo) for e in eventi) in (99, 100)


# --- Dita sullo schermo del Mac ---


class Finto:
    def __init__(self):
        self.fatti, self.ora = [], 0.0

    def muovi_a(self, x, y):
        self.fatti.append(("va", x, y))

    def tasto_mouse(self, tasto, giu):
        self.fatti.append((tasto, giu))

    def scorri(self, destra, su):
        self.fatti.append(("scorre", destra, su))


@pytest.fixture
def dita():
    finto = Finto()
    return Tocco((0, 0, 1001, 1001), Mano(finto, lambda: finto.ora).inietta), finto


def punto(n):
    return -(-n * SCALA // 1000)


def test_un_tocco_e_un_clic(dita):
    tocco, finto = dita
    tocco.gestisci([[0, GIU, punto(50), punto(60)]])
    assert finto.fatti == [("va", 50, 60)]  # potrebbe arrivare un altro dito: non si preme ancora
    tocco.gestisci([[0, SU, punto(50), punto(60)]])
    assert finto.fatti[1:] == [("sinistro", True), ("sinistro", False)]


def test_un_dito_che_si_muove_trascina(dita):
    tocco, finto = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[0, MUOVE, punto(3), 0]])  # tremolio
    tocco.gestisci([[0, MUOVE, punto(40), 0]])
    tocco.gestisci([[0, SU, punto(50), 0]])
    assert finto.fatti == [
        ("va", 0, 0), ("sinistro", True), ("va", 40, 0), ("va", 50, 0), ("sinistro", False),
    ]  # fmt: skip


def test_un_dito_fermo_a_lungo_e_il_clic_destro(dita):
    tocco, finto = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.mantieni()
    finto.ora = LUNGO + 0.1
    tocco.mantieni()
    tocco.gestisci([[0, SU, 0, 0]])
    assert finto.fatti == [("va", 0, 0), ("destro", True), ("destro", False)]


def test_due_dita_scorrono_senza_cliccare(dita):
    tocco, finto = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[1, GIU, punto(100), 0]])
    tocco.gestisci([[0, MUOVE, 0, punto(20)], [1, MUOVE, punto(100), punto(20)]])
    tocco.gestisci([[0, SU, 0, punto(20)]])
    tocco.gestisci([[1, SU, punto(100), punto(20)]])
    assert finto.fatti[0] == ("va", 0, 0)
    assert all(f[0] == "scorre" for f in finto.fatti[1:])
    assert sum(f[2] for f in finto.fatti[1:]) == 20


def test_se_il_telefono_sparisce_il_tasto_si_alza(dita):
    tocco, finto = dita
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.rilascia()
    assert finto.fatti == [("va", 0, 0)]  # nessun clic a sorpresa
    tocco.gestisci([[0, GIU, 0, 0]])
    tocco.gestisci([[0, MUOVE, punto(40), 0]])
    tocco.rilascia()
    assert finto.fatti[-1] == ("sinistro", False)


# --- Video ---


def test_il_video_e_nel_formato_di_android():
    dati = b"\0\0\0\2\x65\1" + b"\0\0\0\3\x06ab"
    assert h264_mac.con_inizi(dati, [b"S", b"P"]) == b"".join(
        h264_mac.INIZIO + p for p in (b"S", b"P", b"\x65\1", b"\x06ab")
    )
    assert h264_mac.con_inizi(b"\0\0\0\2\x41\1", [b"S", b"P"]) == h264_mac.INIZIO + b"\x41\1"


def test_i_parametri_del_video():
    assert h264_mac.parametri(b"\1\x42\0\x1e\xff\xe1\0\2SS\1\0\3PPP") == [b"SS", b"PPP"]


def test_il_codificatore_comprime_ogni_fotogramma():
    esito, immagine = Quartz.CVPixelBufferCreate(
        None, 640, 360, Quartz.kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange, {}, None
    )
    assert esito == 0
    codificatore = h264_mac.Codificatore(640, 360)
    try:
        primo, secondo = codificatore.comprimi(immagine), codificatore.comprimi(immagine)
    finally:
        codificatore.chiudi()
    tipi = [p[0] & 0x1F for p in primo.split(h264_mac.INIZIO)[1:]]
    assert tipi[:2] == [7, 8] and 5 in tipi  # parametri, poi un'immagine completa
    assert secondo.startswith(h264_mac.INIZIO)


# --- Schede di Chrome ---


@pytest.fixture
def chrome(monkeypatch):
    mondo = {"chiesti": [], "aperti": [], "finestre": [
        {"id": "7", "attiva": 1, "schede": ["1", "2"], "titoli": ["Halo", ""],
         "indirizzi": ["https://www.paramountplus.com/it/show", "https://google.com/"]},
        {"id": "8", "attiva": 0, "schede": ["3"], "titoli": ["Posta"], "indirizzi": ["https://posta.it/"]},
    ]}  # fmt: skip

    def chiedi(*argomenti):
        mondo["chiesti"].append(argomenti)
        return mondo["finestre"] if argomenti == ("leggi",) else []

    monkeypatch.setattr(schede, "_chiedi", chiedi)
    monkeypatch.setattr(schede, "_chrome_installato", lambda: True)
    monkeypatch.setattr(schede, "_aperti", {})
    monkeypatch.setattr(schede.threading.Timer, "start", lambda s: None)
    monkeypatch.setattr(mac, "apri_indirizzo", lambda *a: mondo["aperti"].append(a))
    return mondo


def test_le_schede_arrivano_senza_indirizzi(chrome):
    righe = schede.leggi()
    assert [(r["id"], r["titolo"], r["finestra"], r["attiva"]) for r in righe] == [
        ("7.1", "Halo", 1, False), ("7.2", "Senza titolo", 1, True), ("8.3", "Posta", 2, True),
    ]  # fmt: skip
    assert "http" not in str(righe)
    schede.apri("7.1")
    schede.chiudi("9.9")  # mai vista: non si chiede nulla
    assert chrome["chiesti"] == [("leggi",), ("apri", "7", "1")]
    assert schede.davanti() == {"titolo": "Senza titolo", "indirizzo": "https://google.com/"}


def test_un_sito_gia_aperto_non_si_riapre(chrome):
    schede.apri_sito("https://www.paramountplus.com/", "Paramount+")
    assert chrome["chiesti"][-1] == ("apri", "7", "1") and not chrome["aperti"]
    schede.apri_sito("https://streaming.it", "Streaming")
    assert chrome["aperti"] == [("https://streaming.it", schede.CHROME)]
    chrome["finestre"][1]["schede"].append("4")
    chrome["finestre"][1].update(attiva=1, titoli=["Posta", "Film"], indirizzi=["https://posta.it/", "https://altro.it/x"])
    schede._ricorda("https://streaming.it", {"7.1", "7.2", "8.3"})  # il sito ha rimandato altrove
    schede.apri_sito("https://streaming.it", "Streaming")
    assert chrome["chiesti"][-1] == ("apri", "8", "4") and len(chrome["aperti"]) == 1


# --- Letture vere di questo Mac: si controlla solo che abbiano senso ---


def test_programmi_e_icone():
    trovati = programmi.elenco()
    finder = "/System/Library/CoreServices/Finder.app"
    assert finder in trovati and len(trovati) > 20
    assert all(p["nome"] and not p["nome"].endswith(".app") for p in trovati.values())
    assert loghi_mac.immagine(finder).getbbox() and loghi_mac.immagine("Finder").getbbox()
    with pytest.raises(OSError):
        loghi_mac.immagine("Programma Inesistente")


def test_volumi():
    for riga in audio.leggi_volumi():
        assert riga["nome"] and 0 <= riga["livello"] <= 100 and isinstance(riga["muto"], bool)
    assert audio.audio_acceso() in (True, False, None)
    assert audio.microfono_acceso() in (True, False, None)


@pytest.fixture
def microfoni(monkeypatch):
    """Tre microfoni inventati: id -> muto. Quello di Teams dice di sì e resta acceso."""
    muti, tipi = {1: 0, 2: 0, 3: None}, {1: b"bltn", 2: b"virt", 3: b"ccwd"}

    def scrivi(quale, proprieta, ambito, valore):
        if quale != 2:
            muti[quale] = valore.value

    monkeypatch.setattr(audio, "OBBEDISCE_ENTRO", 0)
    monkeypatch.setattr(audio, "_dispositivi", lambda ambito: list(muti))
    monkeypatch.setattr(audio, "_predefinito", lambda ambito: 1)
    monkeypatch.setattr(audio, "_regolabile", lambda quale, *_: muti[quale] is not None)
    monkeypatch.setattr(audio, "_cursori", lambda *_: [])
    monkeypatch.setattr(audio, "_testo", lambda *_: "Teams")
    monkeypatch.setattr(audio, "_scrivi", scrivi)
    monkeypatch.setattr(
        audio,
        "_leggi",
        lambda quale, cosa, *_: int.from_bytes(tipi[quale], "big") if cosa == "tran" else muti[quale],
    )
    return muti


def test_un_microfono_finto_non_nasconde_che_gli_altri_sono_spenti(microfoni):
    interruttori.commuta("microfono")
    assert microfoni[1] == 1 and audio.microfono_acceso() is False
    interruttori.commuta("microfono")
    assert microfoni[1] == 0 and audio.microfono_acceso() is True


@pytest.mark.parametrize("ostinato", [2, 3])
def test_se_quello_in_uso_non_si_spegne_lo_si_dice(microfoni, monkeypatch, ostinato):
    monkeypatch.setattr(audio, "_predefinito", lambda ambito: ostinato)
    with pytest.raises(OSError, match="Teams non si può spegnere"):
        interruttori.commuta("microfono")
    assert microfoni[1] == 0  # gli altri tornano com'erano


@pytest.mark.parametrize("con_muto", [True, False])
def test_alzare_il_volume_toglie_il_muto(monkeypatch, con_muto):
    uscita = {"volm": 0.5, "mute": 0}
    monkeypatch.setattr(audio, "_prima", {})
    monkeypatch.setattr(audio, "_predefinito", lambda ambito: 1)
    monkeypatch.setattr(audio, "_cursori", lambda *_: [("volm", 0)])
    monkeypatch.setattr(audio, "_regolabile", lambda _, quale, *__: quale != "mute" or con_muto)
    monkeypatch.setattr(audio, "_leggi", lambda _, quale, *__: uscita[quale])
    monkeypatch.setattr(audio, "_scrivi", lambda _, quale, __, valore, *___: uscita.update({quale: valore.value}))
    assert audio.regola_audio(0) == (50, False)
    assert audio.regola_audio(-5) == (45, False)
    audio.accendi_audio(False)
    assert audio.regola_audio(0)[1] is True
    assert audio.regola_audio(5) == (50, False)
    for _ in range(12):
        ultimo = audio.regola_audio(5)
    assert ultimo == (100, False)
    monkeypatch.setattr(audio, "_cursori", lambda *_: [])
    assert audio.regola_audio(5) is None


def test_temperature_e_carichi():
    assert temperature.leggi()[0]["icona"] == "cpu"
    assert {"cpu", "ram"} <= {r["id"] for r in carichi.leggi()}
    assert sensori_mac.smc("????") is None
    assert sensori_mac.numero(b"sp78", b"\x32\x80") == 50.5


def test_le_azioni_pronte_parlano_mac():
    assert modifiche.PRONTE["copia"]["scorciatoia"] == "cmd+c"
    assert not modifiche.SOLO_WINDOWS & modifiche.PRONTE.keys()
    assert all("comando" not in p for p in modifiche.PRONTE.values())


def test_monitor_e_sospensione_senza_permessi_speciali(monkeypatch):
    comandi = []
    monkeypatch.setattr(energia.subprocess, "run", lambda c, **_: comandi.append(c[-1]))
    energia.sospendi()
    energia.schermo()
    assert comandi == ["sleepnow", "displaysleepnow"]


def test_senza_chrome_il_sito_si_apre_lo_stesso(chrome, monkeypatch):
    monkeypatch.setattr(schede, "_chrome_installato", lambda: False)
    schede.apri_sito(siti.normalizza("raiplay.it"), "RaiPlay")
    assert chrome["aperti"] == [("https://raiplay.it",)] and not chrome["chiesti"]
