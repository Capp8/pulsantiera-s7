"""Serve la pagina, riceve i tocchi, esegue le azioni e rimanda lo stato."""

import asyncio
import hashlib
import json
import logging
import re
import secrets
import shutil
import socket
import subprocess
import time
from collections import deque
from collections.abc import Iterable
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import MAC, claude, interruttori, lingua, loghi, modifiche, schermo, sistema, siti, vassoio
from .azioni import Tasto, esegui
from .configurazione import Config, ErroreConfig, carica
from .letture import scheda
from .lingua import tr
from .piattaforma import audio, carichi, programmi, schede, schermo_virtuale, scrivania, temperature
from .telecomando import Telecomando
from .telefono import Telefono
from .tunnel import Tunnel

HOST = "127.0.0.1"
PORTA = 8765
ORIGINE = f"http://{HOST}:{PORTA}"
CARTELLA = Path(__file__).parent / "pagina"
FILE_PAGINA = {
    "stile.css": "text/css",
    "icone.js": "text/javascript",
    "inglese.js": "text/javascript",
    "base.js": "text/javascript",
    "telecomando.js": "text/javascript",
    "impostazioni.js": "text/javascript",
    "modifica.js": "text/javascript",
    "claude.js": "text/javascript",
    "guida.js": "text/javascript",
    "pagina.js": "text/javascript",
}
# La pagina usa solo i suoi file. Nessun sito può incorniciarla e rubare i clic.
POLITICA = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    f"img-src 'self' data:; connect-src 'self' ws://{HOST}:{PORTA}; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
FILE_CONFIG = Path(__file__).parent.parent / "config.yaml"
ESEMPIO = "config.esempio.mac.yaml" if MAC else "config.esempio.yaml"

log = logging.getLogger("uvicorn.error")

# Nuovo a ogni avvio. Un altro sito non può leggerlo, perché non può leggere la pagina.
TOKEN = secrets.token_urlsafe(32)

config = Config(())
stati: dict[str, dict] = {}
telefono = Telefono()
tunnel = Tunnel(HOST, PORTA)
assistente = claude.Claude(FILE_CONFIG.with_name("claude.json"))
# Ultimi valori mandati alle pagine che mostrano dati del PC.
letture: dict[str, list] = {"volumi": [], "temperature": [], "carichi": [], "schede": []}
info: dict = {}  # barra in alto: collegamento, batteria del telefono, temperatura CPU
gradi_cpu: deque[int] = deque(maxlen=5)  # ultimi dieci secondi
info_dalle = 0.0  # prima di quest'ora la barra in alto non si aggiorna di nuovo
storia: dict[str, deque] = {}  # ultimi valori dei carichi, per i grafici
PUNTI = 60  # quanti, gli stessi di pagina.js
guardano: dict[WebSocket, str] = {}  # tipo della pagina davanti a ciascuno, "" a schermo spento
conto: asyncio.Task | None = None  # spegnimento in arrivo, ancora annullabile
SECONDI_CONTO = 5
catalogo: dict[str, dict] = {}  # programmi installati, dall'ultima richiesta del telefono
vista = 0  # versione di config.yaml già caricata
blocco_config = asyncio.Lock()
collegati: set[WebSocket] = set()
in_corso: set[asyncio.Task] = set()


def usa(nuova: Config) -> None:
    """Passa a una nuova configurazione, conservando lo stato dei tasti rimasti."""
    global config, stati
    config = nuova
    telefono.wifi = nuova.wifi
    if lingua.usa(nuova.lingua):
        for righe in letture.values():  # nella lingua di prima
            righe.clear()
        vassoio.aggiorna()
    stati = {id_: stati.get(id_, {"stato": "fermo", "dettaglio": ""}) for id_, t in nuova.tasti.items() if t.tasti is None}


def _modificata() -> int:
    try:
        return FILE_CONFIG.stat().st_mtime_ns
    except OSError:  # alcuni editor cancellano e riscrivono il file
        return 0


async def segui_config() -> None:
    global vista
    while True:
        await asyncio.sleep(1)
        attuale = _modificata()
        if attuale in (vista, 0):
            continue
        vista = attuale
        try:
            usa(carica(FILE_CONFIG))
        except ErroreConfig as errore:
            log.error(tr("config.yaml non valido, restano i tasti di prima: %s", "invalid config.yaml, keeping the previous buttons: %s"), errore)
            continue
        log.info(tr("config.yaml ricaricato", "config.yaml reloaded"))
        await invia_a_tutti(await asyncio.to_thread(messaggio_pagine))
        in_disparte(prendi_loghi())


async def prendi_loghi() -> None:
    """Scarica i loghi dei siti che mancano e li manda appena arrivano."""
    for tasto in list(config.tasti.values()):
        if tasto.sito and not tasto.icona and not siti.logo(tasto.sito):
            logo = await asyncio.to_thread(siti.scarica_logo, tasto.sito)
            if logo:
                await invia_a_tutti({"tipo": "logo", "id": tasto.id, "logo": logo})


async def ripeti(secondi: float, funzione) -> None:
    """Ripete una lettura finché c'è almeno una pulsantiera aperta."""
    while True:
        if collegati:
            try:
                await funzione()
            except Exception as errore:  # un sensore rotto non deve fermare gli altri
                log.warning("%s: %s", funzione.__name__, errore)
        await asyncio.sleep(secondi)


async def segui_popup() -> None:
    """Anche senza telefoni collegati: il popup dà fastidio pure a chi usa il mouse."""
    while True:
        await asyncio.sleep(1)
        if config.chiudi_popup and not MAC:
            try:
                if await asyncio.to_thread(scrivania.popup.controlla, config.chiudi_popup):
                    log.info(tr("popup: avviata l'attività %s", "popup: started the task %s"), config.chiudi_popup)
            except (OSError, subprocess.SubprocessError) as errore:
                log.warning("popup: %s", errore)


async def aggiorna_interruttori() -> None:
    for tasto in list(config.tasti.values()):
        if tasto.interruttore and stati[tasto.id]["stato"] != "in_corso":
            acceso = await asyncio.to_thread(interruttori.acceso, tasto.interruttore)
            nuovo = {True: "acceso", False: "spento", None: "fermo"}[acceso]
            if stati.get(tasto.id, {}).get("stato") not in (nuovo, "in_corso"):
                await cambia_stato(tasto.id, nuovo)


def ha_pagina(tipo: str) -> bool:
    return any(p.tipo == tipo for p in config.pagine)


def chi_guarda(tipo: str) -> list[WebSocket]:
    return [ws for ws, davanti in guardano.items() if davanti == tipo]


async def aggiorna_volumi() -> None:
    if chi_guarda("volumi"):
        await manda_lettura("volumi", await asyncio.to_thread(audio.leggi_volumi))


async def aggiorna_temperature() -> None:
    if ha_pagina("temperature"):
        righe = await asyncio.to_thread(temperature.leggi)
        if telefono.batteria:
            gradi, livello = telefono.batteria
            righe.append(scheda(tr("Telefono", "Phone"), "telefono", gradi, tr(f"batteria al {livello}%", f"battery at {livello}%"), 40, 45))
        gradi_cpu.extend(r["gradi"] for r in righe if r["icona"] == "cpu" and r["gradi"] is not None)
        await manda_lettura("temperature", righe)
        righe = await asyncio.to_thread(carichi.leggi)
        for r in righe:
            valore = r["valore"] if r["percento"] is None else r["percento"]
            if valore not in ("n.d.", "n/a"):
                storia.setdefault(r["id"], deque(maxlen=PUNTI)).append(float(valore))
        await manda_lettura("carichi", righe)


async def aggiorna_schede() -> None:
    # Solo mentre la si guarda: interrogare Chrome di continuo sarebbe lavoro sprecato.
    if chi_guarda("schede"):
        await manda_lettura("schede", await asyncio.to_thread(schede.leggi))


async def aggiorna_info() -> None:
    """La temperatura balla di continuo: al telefono basta la media, ogni dieci secondi."""
    global info, info_dalle
    batteria = telefono.batteria[1] if telefono.batteria else None
    cpu = round(sum(gradi_cpu) / len(gradi_cpu)) if gradi_cpu else None
    schermi = list(schermo.schermi().values()) if config.schermi_pc else []
    nuova = {"via": telefono.via, "batteria": batteria, "cpu": cpu, "schermi": schermi}
    presto = time.monotonic() < info_dalle and all(nuova[c] == info.get(c) for c in ("via", "schermi"))
    if nuova != info and not presto:
        info, info_dalle = nuova, time.monotonic() + 10
        await invia_a_tutti({"tipo": "info", **info}, [ws for ws in collegati if guardano.get(ws) != ""])


def lettura(tipo: str) -> dict:
    messaggio = {"tipo": tipo, "righe": letture[tipo]}
    if tipo == "carichi":
        messaggio["storia"] = {id_: list(valori) for id_, valori in storia.items()}
    return messaggio


async def manda_lettura(tipo: str, righe: list) -> None:
    """Ai soli telefoni che hanno davanti quella pagina: gli altri si sveglierebbero per niente."""
    if righe != letture[tipo]:
        letture[tipo] = righe
        await invia_a_tutti(lettura(tipo), chi_guarda("temperature" if tipo == "carichi" else tipo))


async def cambia_vista(ws: WebSocket, tipo) -> None:
    """Il telefono ha cambiato pagina, o ha spento lo schermo: riceve subito i dati di ciò che vede."""
    prima = guardano.get(ws)
    guardano[ws] = tipo if isinstance(tipo, str) else ""
    tunnel.riposa(not any(guardano.values()))
    try:
        if prima == "" and tipo:
            await ws.send_json({"tipo": "info", **info})
        if tipo == "volumi":
            await aggiorna_volumi()
        elif tipo == "schede":
            await aggiorna_schede()
        for nome in {"temperature": ("temperature", "carichi")}.get(tipo, (tipo,)):
            if nome in letture:
                await ws.send_json(lettura(nome))
    except Exception as errore:  # Chrome chiuso, o il telefono è appena andato via
        log.warning("%s: %s", tipo, errore)


@asynccontextmanager
async def ciclo_di_vita(_: FastAPI):
    global vista
    vista = _modificata()
    usa(carica(FILE_CONFIG))
    if config.schermi_pc:  # rimasto acceso se il PC si era spento mentre il telefono lo mostrava
        schermo_virtuale.spegni_se_serve()
    ciclo = asyncio.get_running_loop()
    telefono.quando_cambia(
        lambda indirizzo: ciclo.call_soon_threadsafe(tunnel.usa, indirizzo, telefono.chiave)
    )
    telefono.start()
    lavori = [
        asyncio.create_task(segui_config()),
        asyncio.create_task(segui_popup()),
        asyncio.create_task(ripeti(1, aggiorna_interruttori)),
        asyncio.create_task(ripeti(1, aggiorna_volumi)),
        asyncio.create_task(ripeti(2, aggiorna_temperature)),
        asyncio.create_task(ripeti(2, aggiorna_info)),
        asyncio.create_task(ripeti(1.5, aggiorna_schede)),
    ]
    in_disparte(prendi_loghi())
    yield
    for lavoro in lavori:
        lavoro.cancel()
    tunnel.usa(None)
    telefono.ferma()
    if config.schermi_pc:
        schermo_virtuale.spegni_se_serve()


app = FastAPI(lifespan=ciclo_di_vita, docs_url=None, redoc_url=None, openapi_url=None)
# Blocca il DNS rebinding: un dominio esterno che punta a 127.0.0.1 ha un altro Host.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=[HOST])


def versione() -> str:
    """Cambia insieme ai file della pagina: il telefono li conserva e li richiede solo se sono nuovi."""
    return hashlib.sha256(b"".join((CARTELLA / n).read_bytes() for n in FILE_PAGINA)).hexdigest()[:16]


@app.get("/")
def pagina() -> HTMLResponse:
    html = (CARTELLA / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
    html = html.replace("__LINGUA__", lingua.attuale)
    html = re.sub(r'(/pagina/[a-z]+\.(?:js|css))"', rf'\1?v={versione()}"', html)
    return HTMLResponse(
        html,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": POLITICA,
        },
    )


@app.get("/pagina/{nome}")
def file_pagina(nome: str, v: str = "") -> Response:
    if nome not in FILE_PAGINA:
        return Response(status_code=404)
    conserva = "max-age=31536000, immutable" if v == versione() else "no-store"
    return Response(
        (CARTELLA / nome).read_bytes(),
        media_type=FILE_PAGINA[nome],
        headers={"Cache-Control": conserva},
    )


@app.get("/logo/{chiave}")
def logo(chiave: str) -> Response:
    dati = loghi.png(chiave)
    if dati is None:
        return Response(status_code=404)
    return Response(dati, media_type="image/png", headers={"Cache-Control": "max-age=86400"})


@app.get("/vivo")
def vivo() -> Response:
    return Response(status_code=204)


@app.post("/claude")
async def da_claude(richiesta: Request) -> Response:
    """Chiamato dagli hook di Claude Code, che conoscono la chiave di claude.json."""
    chiave = richiesta.headers.get(claude.INTESTAZIONE, "")
    if not secrets.compare_digest(chiave.encode(), assistente.chiave.encode()):
        return Response(status_code=403)
    try:
        evento = await richiesta.json()
    except ValueError:
        return Response(status_code=400)
    if not isinstance(evento, dict):
        return Response(status_code=400)

    async def avvisa() -> None:
        await invia_a_tutti(assistente.stato())

    async def c_e_ancora() -> bool:
        # Senza telefoni, o se Claude ha smesso di aspettare, la domanda torna sul PC.
        return bool(collegati) and ha_pagina("claude") and not await richiesta.is_disconnected()

    return JSONResponse(await assistente.ricevi(evento, avvisa, c_e_ancora))


async def usa_claude(messaggio: dict) -> None:
    match messaggio["claude"]:
        case "apri":
            await asyncio.to_thread(claude.apri)
        case "attesa":
            assistente.scegli_attesa(messaggio.get("secondi"))
            await invia_a_tutti(assistente.stato())
        case "rispondi":
            assistente.rispondi(messaggio.get("id"), messaggio.get("risposte"))


def aspetto(tasto: Tasto) -> dict:
    # Al telefono vanno solo id, nome, icona e stato: mai comandi o percorsi.
    logo = None
    if not tasto.icona and tasto.programma:
        logo = loghi.logo(tasto.programma)
    elif not tasto.icona and tasto.sito:
        logo = siti.logo(tasto.sito)
    if tasto.tasti is not None:
        dentro = [aspetto(t) for t in tasto.tasti]
        return {"id": tasto.id, "nome": lingua.nome(tasto.nome), "icona": tasto.icona, "tasti": dentro}
    return {
        "id": tasto.id,
        "nome": lingua.nome(tasto.nome),
        "logo": logo,
        "icona": tasto.icona or (None if logo else "internet" if tasto.sito else "avvia"),
        "programma": bool(tasto.programma),
        "sito": bool(tasto.sito),  # come un programma, può mostrare il suo logo
        "domanda": sistema.domanda(tasto.sistema),
        "nota": sistema.nota(tasto.sistema),
        "volume": tasto.interruttore == "audio",  # tenuto premuto apre il volume a tutto schermo
        **stati[tasto.id],
    }


def messaggio_pagine() -> dict:
    return {
        "tipo": "pagine",
        "eco": True,  # la pagina può controllare se questo canale è ancora vivo
        "sistema": "macos" if MAC else "windows",
        "lingua": config.lingua,  # None: al primo avvio il telefono la chiede
        "carichi": lettura("carichi"),
        "claude": assistente.stato(),
        "info": info,
        "mac": sistema.indirizzo_mac(telefono.ip()),
        "pagine": [
            {
                "id": p.id,
                "icona": p.icona,
                "nome": lingua.nome(p.nome),
                "tipo": p.tipo,
                "tasti": [aspetto(t) for t in p.tasti],
                "righe": letture.get(p.tipo, []),
            }
            for p in config.pagine
        ],
    }


async def invia_a_tutti(messaggio: dict, chi: Iterable[WebSocket] | None = None) -> None:
    for ws in list(collegati if chi is None else chi):
        try:
            await ws.send_json(messaggio)
        except (RuntimeError, WebSocketDisconnect):
            collegati.discard(ws)


async def cambia_stato(id_: str, stato: str, dettaglio: str = "") -> None:
    if id_ not in stati:  # tolto da config.yaml mentre lavorava
        return
    stati[id_] = {"stato": stato, "dettaglio": dettaglio}
    await invia_a_tutti({"tipo": "stato", "id": id_, **stati[id_]})


async def premi(tasto: Tasto) -> None:
    await cambia_stato(tasto.id, "in_corso")
    try:
        riuscito, dettaglio = await asyncio.to_thread(esegui, tasto)
    except Exception as errore:  # un tasto rotto non deve restare "in corso"
        riuscito, dettaglio = False, str(errore)
    if riuscito and tasto.interruttore:
        await cambia_stato(tasto.id, "fermo")
        await aggiorna_interruttori()
    elif riuscito and not tasto.mostra_esito:
        await cambia_stato(tasto.id, "fermo")
    else:
        await cambia_stato(tasto.id, "ok" if riuscito else "errore", dettaglio)


async def fra_poco(tasto: Tasto) -> None:
    """Spegnimento e simili: cinque secondi per ripensarci, poi parte."""
    global conto
    try:
        for secondi in range(SECONDI_CONTO, 0, -1):
            await invia_a_tutti({"tipo": "conto", "nome": lingua.nome(tasto.nome), "secondi": secondi})
            await asyncio.sleep(1)
    finally:
        conto = None
        await invia_a_tutti({"tipo": "conto", "nome": lingua.nome(tasto.nome), "secondi": 0})
    log.info("dal telefono: %s", tasto.nome)
    await premi(tasto)


async def usa_schede(messaggio: dict) -> None:
    """Apre o chiude una scheda di Chrome, o preme un comando del browser."""
    id_, comando = messaggio.get("scheda"), messaggio.get("browser")
    try:
        if isinstance(comando, str) and comando in schede.COMANDI:
            await asyncio.to_thread(schede.comanda, comando)
        elif isinstance(id_, str):
            azione = schede.chiudi if messaggio.get("chiudi") is True else schede.apri
            await asyncio.to_thread(azione, id_)
        await asyncio.sleep(0.25)  # il tempo che Chrome aggiorni la barra
        await aggiorna_schede()
    except Exception as errore:  # scheda chiusa nel frattempo
        log.warning("schede: %s", errore)


async def manda_catalogo(ws: WebSocket) -> None:
    """Ciò da cui il telefono può creare un tasto."""
    global catalogo
    try:
        catalogo = await asyncio.to_thread(programmi.elenco)
    except Exception as errore:
        log.warning("programmi: %s", errore)
    await ws.send_json(
        {
            "tipo": "catalogo",
            "programmi": [
                {"id": id_, "nome": p["nome"], "logo": loghi.prenota(p["programma"])}
                for id_, p in catalogo.items()
            ],
            "pronte": [
                {
                    "id": id_,
                    "nome": lingua.nome(p["nome"]),
                    "icona": p.get("icona") or p.get("interruttore") or p.get("sistema"),
                }
                for id_, p in modifiche.PRONTE.items()
            ],
        }
    )


async def manda_scheda(ws: WebSocket) -> None:
    """La scheda di Chrome che si sta guardando sul PC, quando il telefono vuole farne un tasto."""
    try:
        scheda = await asyncio.to_thread(schede.davanti)
    except Exception as errore:
        log.warning("schede: %s", errore)
        scheda = None
    if scheda:
        await ws.send_json({"tipo": "scheda_davanti", **scheda})
    else:
        await ws.send_json({"tipo": "avviso", "testo": tr("In Chrome non c'è un sito aperto davanti", "Chrome has no website open in front")})


async def modifica(ws: WebSocket, richiesta: dict) -> None:
    global vista
    async with blocco_config:
        try:
            nuova = await asyncio.to_thread(modifiche.applica, FILE_CONFIG, richiesta, catalogo)
        except (ErroreConfig, OSError) as errore:
            await ws.send_json({"tipo": "avviso", "testo": str(errore)})
            await ws.send_json(await asyncio.to_thread(messaggio_pagine))
            return
        vista = _modificata()
        usa(nuova)
    await invia_a_tutti(await asyncio.to_thread(messaggio_pagine))
    in_disparte(prendi_loghi())
    await aggiorna_interruttori()


def segna_batteria(dati) -> None:
    """Temperatura e carica del telefono, lette dall'app."""
    gradi, livello = (dati.get("gradi"), dati.get("livello")) if isinstance(dati, dict) else (None, None)
    if type(gradi) in (int, float) and -40 <= gradi <= 120 and type(livello) is int and 0 <= livello <= 100:
        telefono.batteria = (float(gradi), livello)


def in_disparte(lavoro) -> asyncio.Task:
    """Avvia un lavoro lungo senza fermare la lettura dei messaggi."""
    attivita = asyncio.create_task(lavoro)
    in_corso.add(attivita)
    attivita.add_done_callback(in_corso.discard)
    return attivita


async def regola(messaggio: dict) -> None:
    """Volume o muto di una riga della pagina volumi. Gli id sconosciuti non fanno nulla."""
    id_, livello = messaggio["volume"], messaggio.get("livello")
    try:
        if type(livello) is int and 0 <= livello <= 100:
            await asyncio.to_thread(audio.imposta_volume, id_, livello)
        elif messaggio.get("muto") is True:
            await asyncio.to_thread(audio.cambia_muto, id_)
            await aggiorna_volumi()
    except Exception as errore:  # programma chiuso nel frattempo
        log.warning("volume: %s", errore)


async def alza(ws: WebSocket, passo) -> None:
    """Alza o abbassa il volume di tutto il computer, poi dice a che punto è; con 0 lo dice soltanto."""
    if type(passo) is not int or abs(passo) > 10:
        return
    try:
        esito = await asyncio.to_thread(audio.regola_audio, passo)
    except Exception as errore:  # uscita scollegata nel frattempo
        log.warning("volume: %s", errore)
        esito = None
    livello, muto = esito or (None, False)
    await ws.send_json({"tipo": "volume", "livello": livello, "muto": muto})


async def telecomanda(ws: WebSocket, telecomando: Telecomando, messaggio: dict) -> None:
    # Senza thread: SendInput dura microsecondi e l'ordine dei movimenti va rispettato.
    try:
        avviso = telecomando.gestisci(messaggio)
    except OSError as errore:
        avviso = str(errore)
    if avviso:
        await ws.send_json({"tipo": "avviso", "testo": avviso})


async def accetta(ws: WebSocket) -> bool:
    """Apre il WebSocket solo alla nostra pagina (o alla nostra app); agli altri lo chiude."""
    # Il token viaggia come sottoprotocollo e non nell'indirizzo, che finisce nei log.
    protocolli = ws.scope.get("subprotocols") or []
    token = protocolli[1] if len(protocolli) == 2 else ""
    if ws.headers.get("origin") != ORIGINE or not secrets.compare_digest(
        token.encode(), TOKEN.encode()
    ):
        await ws.close(code=1008)
        return False
    await ws.accept(subprotocol="pulsantiera")
    return True


@app.websocket("/schermo")
async def schermo_del_pc(ws: WebSocket) -> None:
    if not await accetta(ws):
        return
    if config.schermi_pc:
        quale = ws.query_params.get("quale", "")
        await schermo.servi(ws, int(quale) if re.fullmatch("[1-9]", quale) else 2)
    else:
        await ws.send_json({"avviso": tr("Gli schermi del PC sono disattivati in config.yaml", "The PC screens are turned off in config.yaml")})
        await ws.close()


@app.websocket("/ws")
async def canale(ws: WebSocket) -> None:
    global conto, info_dalle
    if not await accetta(ws):
        return

    await ws.send_json(messaggio_pagine())
    collegati.add(ws)
    info_dalle = 0
    telecomando = Telecomando()
    try:
        while True:
            try:
                messaggio = json.loads(await ws.receive_text())
            except ValueError:
                continue
            if not isinstance(messaggio, dict):
                continue
            if messaggio.get("eco") is True:
                await ws.send_json({"tipo": "eco"})
                continue
            if isinstance(messaggio.get("volume"), str):
                await regola(messaggio)
                continue
            if "alza" in messaggio:
                await alza(ws, messaggio["alza"])
                continue
            if messaggio.keys() & {"mouse", "tasto", "testo"}:
                # Solo se config.yaml ha una pagina che li usa.
                if ha_pagina("trackpad") or ha_pagina("tastiera"):
                    await telecomanda(ws, telecomando, messaggio)
                continue
            if "vedo" in messaggio:
                in_disparte(cambia_vista(ws, messaggio["vedo"]))
                continue
            if messaggio.keys() & {"scheda", "browser"}:
                if ha_pagina("schede"):
                    in_disparte(usa_schede(messaggio))
                continue
            if "batteria" in messaggio:
                segna_batteria(messaggio["batteria"])
                continue
            if "claude" in messaggio:
                in_disparte(usa_claude(messaggio))
                continue
            if messaggio.get("chiedi") == "catalogo":
                in_disparte(manda_catalogo(ws))
                continue
            if messaggio.get("chiedi") == "scheda":
                in_disparte(manda_scheda(ws))
                continue
            if isinstance(messaggio.get("modifica"), dict):
                in_disparte(modifica(ws, messaggio["modifica"]))
                continue
            if messaggio.get("annulla") is True:
                if conto:
                    conto.cancel()
                continue
            # Per i tasti si accetta solo un ID conosciuto, tutto il resto si ignora.
            id_ = messaggio.get("premuto")
            if not isinstance(id_, str) or id_ not in stati:
                continue
            if stati[id_]["stato"] == "in_corso":
                continue
            if sistema.domanda(config.tasti[id_].sistema):
                # Un tocco per sbaglio non spegne il PC: serve anche il sì alla domanda.
                if messaggio.get("confermato") is True and conto is None:
                    conto = in_disparte(fra_poco(config.tasti[id_]))
                continue
            stati[id_] = {"stato": "in_corso", "dettaglio": ""}
            in_disparte(premi(config.tasti[id_]))
    except WebSocketDisconnect:
        pass
    finally:
        collegati.discard(ws)
        guardano.pop(ws, None)
        tunnel.riposa(bool(guardano) and not any(guardano.values()))
        if not collegati:
            telefono.batteria = None
            storia.clear()
            gradi_cpu.clear()
        telecomando.rilascia()


def avvia() -> None:
    lingua.usa(None)  # finché non si legge config.yaml
    if not FILE_CONFIG.exists():  # primo avvio
        shutil.copyfile(FILE_CONFIG.with_name(ESEMPIO), FILE_CONFIG)
        if MAC:
            tutti = FILE_CONFIG.read_text(encoding="utf-8")
            FILE_CONFIG.write_text(modifiche.solo_presenti(tutti, programmi.installato), encoding="utf-8")
    try:
        lingua.usa(carica(FILE_CONFIG).lingua)
    except ErroreConfig as errore:
        raise SystemExit(tr(f"config.yaml non valido: {errore}", f"invalid config.yaml: {errore}")) from None
    if scrivania.privilegio_basso():
        log.warning(tr(*scrivania.SENZA_PRIVILEGIO))
    with socket.socket() as prova:
        if prova.connect_ex((HOST, PORTA)) == 0:
            raise SystemExit(tr(f"la porta {PORTA} è occupata: la pulsantiera è già avviata?", f"port {PORTA} is in use: is Pulsantiera already running?"))

    servizio = uvicorn.Server(
        uvicorn.Config(
            app, host=HOST, port=PORTA, access_log=False, timeout_graceful_shutdown=2,
            # Aprire un canale costa al telefono un decimo di secondo: meglio tenerli aperti.
            timeout_keep_alive=3600,
            # Se il telefono sparisce se ne accorge il tunnel: controllare anche qui lo sveglierebbe.
            ws_ping_interval=None,
            ws_per_message_deflate=False,  # messaggi piccoli: comprimerli è solo lavoro in più
            ws_max_size=64 * 1024,
        )  # fmt: skip
    )

    def esci() -> None:
        servizio.should_exit = True

    vassoio.esegui(servizio.run, ORIGINE, str(FILE_CONFIG), esci)
