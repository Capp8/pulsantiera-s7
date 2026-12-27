"""Siti aperti dai tasti: controllo dell'indirizzo, confronto con la barra di Chrome, loghi."""

import hashlib
import io
import ipaddress
import logging
import re
import socket
import threading
import unicodedata
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from PIL import Image, ImageDraw, ImageStat

from . import loghi
from .lingua import tr

log = logging.getLogger("uvicorn.error")

CARTELLA = Path(__file__).parent.parent / "loghi_siti"  # così non si riscaricano a ogni avvio
MASSIMO = 2_000_000  # byte per una pagina o un'icona
# Solo formati semplici: Pillow per altri (EPS) lancerebbe programmi esterni.
FORMATI = ("PNG", "ICO", "JPEG", "WEBP", "GIF")
PICCOLO = 32  # sotto questi pixel il logo sarebbe sgranato: meglio l'icona disegnata

_pronti: dict[str, str] = {}  # dominio -> chiave del logo
_un_download = threading.Lock()


def normalizza(testo) -> str:
    """Indirizzo completo a partire da ciò che si scrive ("paramountplus.com"). ValueError se non va.

    Accetta solo http e https: un tasto non deve poter aprire file o altri programmi.
    """
    testo = testo.strip() if isinstance(testo, str) else ""
    if not re.match(r"[a-z][a-z0-9+.-]*:", testo, re.I) or re.match(r"[^/:]+:\d+(/|$)", testo):
        testo = "https://" + testo
    try:
        parti = urlsplit(testo)
        host = parti.hostname or ""
        parti.port  # noqa: B018  una porta non valida solleva ValueError
    except ValueError:
        raise ValueError(tr("Scrivi un indirizzo come paramountplus.com", "Type an address like paramountplus.com")) from None
    if (
        not re.fullmatch(r"https?://[^\s\"'<>\\^`{|}\x00-\x1f]+", testo, re.I)
        or len(testo) > 2000
        or "@" in parti.netloc
        or not re.fullmatch(r"([\w-]+\.)+[\w-]{2,}|localhost|[\d.]+", host)
    ):
        raise ValueError(tr("Scrivi un indirizzo come paramountplus.com", "Type an address like paramountplus.com"))
    return testo


def dominio(indirizzo: str) -> str:
    """Il sito senza www, "" se il testo non è un indirizzo (per esempio una ricerca)."""
    try:
        host = urlsplit(normalizza(indirizzo)).hostname or ""
    except ValueError:
        return ""
    return host.removeprefix("www.")


def nome(indirizzo: str) -> str:
    return dominio(indirizzo).split(".")[0].capitalize()


def stesso(cercato: str, aperto: str) -> bool:
    """Vero se la scheda aperta è quella del tasto: stesso sito e, se il tasto ha un percorso, quello."""
    a, b = dominio(cercato), dominio(aperto)
    if not a or not b or not (a == b or b.endswith("." + a) or a.endswith("." + b)):
        return False
    percorso = urlsplit(normalizza(cercato)).path.rstrip("/")
    return not percorso or urlsplit(normalizza(aperto)).path.startswith(percorso)


def semplice(testo: str) -> str:
    """Solo lettere e numeri, per cercare "Paramount+" nel titolo di una scheda."""
    testo = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", testo)


# --- Loghi: presi una volta dal sito e conservati ---


class _Icone(HTMLParser):
    def __init__(self):
        super().__init__()
        self.trovate: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag, attributi):
        a = dict(attributi)
        tipo, indirizzo = (a.get("rel") or "").lower(), a.get("href")
        if tag != "link" or "icon" not in tipo or "mask" in tipo or not indirizzo:
            return
        if indirizzo.split("?")[0].lower().endswith(".svg"):  # Pillow non li legge
            return
        misura = re.match(r"(\d+)x", a.get("sizes") or "")
        self.trovate.append(("apple" in tipo, int(misura[1]) if misura else 0, indirizzo))


def _pubblico(indirizzo: str) -> None:
    """OSError se porta a questo PC o alla rete di casa.

    L'indirizzo dell'icona e i rimandi li decide il sito: non devono far bussare il PC al router.
    """
    parti = urlsplit(normalizza(indirizzo))
    porta = parti.port or (443 if parti.scheme.lower() == "https" else 80)
    for *_, (ip, *_) in socket.getaddrinfo(parti.hostname, porta, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(ip.split("%")[0]).is_global:
            raise OSError("indirizzo della rete locale")


class _Rimandi(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, richiesta, fp, codice, messaggio, testate, nuovo):
        _pubblico(nuovo)
        return super().redirect_request(richiesta, fp, codice, messaggio, testate, nuovo)


_rete = urllib.request.build_opener(_Rimandi)


def _scarica(indirizzo: str) -> tuple[bytes, str]:
    _pubblico(indirizzo)
    richiesta = urllib.request.Request(normalizza(indirizzo), headers={"User-Agent": "Mozilla/5.0"})
    with _rete.open(richiesta, timeout=6) as risposta:
        return risposta.read(MASSIMO), risposta.url


def _disegna(dati: bytes) -> bytes:
    """Il logo come le altre icone: quadrato con gli angoli tondi, su bianco se è troppo scuro."""
    immagine = Image.open(io.BytesIO(dati), formats=FORMATI)
    if max(immagine.size) < PICCOLO:
        raise ValueError("icona troppo piccola")
    lato = loghi.LATO
    immagine = immagine.convert("RGBA").resize((lato, lato), Image.Resampling.LANCZOS)
    trasparenza = immagine.getchannel("A")
    if trasparenza.getpixel((2, 2)) < 128:
        if ImageStat.Stat(immagine.convert("L"), trasparenza).mean[0] > 90:
            return _png(immagine)
        fondo = Image.new("RGBA", (lato, lato), "white")
        dentro = immagine.resize((lato * 3 // 4, lato * 3 // 4), Image.Resampling.LANCZOS)
        fondo.alpha_composite(dentro, (lato // 8, lato // 8))
        immagine = fondo
    tondo = Image.new("L", (lato * 4, lato * 4))
    ImageDraw.Draw(tondo).rounded_rectangle((0, 0, lato * 4 - 1, lato * 4 - 1), lato * 4 * 14 // 48, 255)
    immagine.putalpha(tondo.resize((lato, lato), Image.Resampling.LANCZOS))
    return _png(immagine)


def _png(immagine: Image.Image) -> bytes:
    uscita = io.BytesIO()
    immagine.save(uscita, "PNG", optimize=True)
    return uscita.getvalue()


def _cerca_logo(indirizzo: str) -> bytes | None:
    base, candidate = indirizzo, []
    try:
        pagina, base = _scarica(indirizzo)
        lettore = _Icone()
        lettore.feed(pagina.decode("utf-8", "replace"))
        candidate = [i for _, _, i in sorted(lettore.trovate, key=lambda t: t[:2], reverse=True)]
    except (OSError, ValueError) as errore:
        log.info("logo di %s: %s", dominio(indirizzo), errore)
    for icona in [*candidate[:4], "/apple-touch-icon.png", "/favicon.ico"]:
        try:
            return _disegna(_scarica(urljoin(base, icona))[0])
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
    return None


def _file(sito: str) -> Path:
    return CARTELLA / (hashlib.sha256(sito.encode()).hexdigest()[:20] + ".png")


def logo(indirizzo: str) -> str | None:
    """Chiave del logo, se c'è già. Non usa la rete."""
    sito = dominio(indirizzo)
    if sito not in _pronti and _file(sito).is_file():
        _pronti[sito] = loghi.aggiungi("sito:" + sito, _file(sito).read_bytes())
    return _pronti.get(sito)


def scarica_logo(indirizzo: str) -> str | None:
    with _un_download:
        if not logo(indirizzo):
            dati = _cerca_logo(indirizzo)
            if dati:
                CARTELLA.mkdir(exist_ok=True)
                _file(dominio(indirizzo)).write_bytes(dati)
        return logo(indirizzo)
