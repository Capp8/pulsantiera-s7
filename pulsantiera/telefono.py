"""Collegamento con il telefono: `adb forward` con il cavo o, se il cavo manca, il Wi-Fi.

Il cavo serve anche ad abbinare: attraverso adb, che il telefono accetta solo da questo PC,
l'app riceve la chiave con cui poi tutto viaggia cifrato (vedi cifra.py). Via Wi-Fi il PC
chiama l'app al suo indirizzo e adb non si usa. La pulsantiera ascolta sempre solo su 127.0.0.1.
"""

import json
import logging
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

from . import MAC
from .lingua import tr

log = logging.getLogger("uvicorn.error")

NIENTE_FINESTRA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PORTA_ADB = 5037
PORTA_WIFI = 8766  # la stessa è in Ponte.kt
APP = "it.pulsantiera.s7"
CANALE = "pulsantiera"  # lo stesso nome è in Ponte.kt
# Il Wi-Fi nell'elenco delle reti del telefono: di solito wlan0, su alcuni modelli wlan1. Vedi anche Ponte.kt.
WIFI = re.compile(r"^\s+inet (\d+\.\d+\.\d+\.\d+)\b.*\bwlan\d+\s*$", re.M)
FILE_WIFI = Path(__file__).parent.parent / "wifi.json"  # chiave e ultimo indirizzo del telefono


# Dove Android Studio mette adb, che da lì non finisce nel PATH.
ADB_DI_ANDROID_STUDIO = (
    "~/Library/Android/sdk/platform-tools/adb" if MAC else "~/AppData/Local/Android/Sdk/platform-tools/adb.exe"
)


def trova_adb() -> str | None:
    altrove = os.path.expanduser(ADB_DI_ANDROID_STUDIO)
    return shutil.which("adb") or (altrove if os.path.isfile(altrove) else None)


class Telefono(threading.Thread):
    def __init__(self, intervallo: float = 3):
        super().__init__(daemon=True, name="telefono")
        self._cambia = lambda indirizzo: None
        self.intervallo = intervallo
        self.adb = trova_adb()
        self._server: subprocess.Popen | None = None
        self._stop = threading.Event()
        self.wifi = False
        self.via: str | None = None  # "cavo" o "Wi-Fi", per la barra in alto della pagina
        self._indirizzo: tuple[str, int] | None = None  # dove risponde adesso il telefono
        self._stati: dict[str, str] = {}
        self._abbinato: str | None = None  # telefono sul cavo che ha già la chiave
        self._avvisato: str | None = None
        self._prossima_rete = 0.0
        # Gradi e percentuale della batteria, mandati dall'app, per la pagina temperature.
        self.batteria: tuple[float, int] | None = None
        try:
            salvati = json.loads(FILE_WIFI.read_text(encoding="utf-8"))
            self.chiave = bytes.fromhex(salvati["chiave"])
            self._ip: str | None = salvati.get("ip")
        except (OSError, ValueError, KeyError, TypeError):
            self.chiave, self._ip = secrets.token_bytes(32), None

    def ip(self) -> str | None:
        """Indirizzo Wi-Fi del telefono, se si è collegato almeno una volta."""
        return self._ip

    def quando_cambia(self, funzione) -> None:
        """Sarà chiamata con l'indirizzo (host, porta) da usare, o None senza telefono."""
        self._cambia = funzione

    def run(self) -> None:
        if not self.adb:
            log.warning(tr("adb non trovato: il telefono si collega solo via Wi-Fi", "adb not found: the phone can only connect over Wi-Fi"))
        ultimo = time.time()
        while not self._stop.is_set():
            if time.time() - ultimo > 60:  # il PC era in sospensione: si riparte da capo
                self._stati, self._abbinato = {}, None
            ultimo = time.time()
            try:
                if self.adb:
                    self._assicura_server()
                self._collega()
            except (OSError, subprocess.SubprocessError) as errore:
                log.warning("telefono: %s", errore)
            self._stop.wait(self.intervallo)

    def ferma(self) -> None:
        self._stop.set()
        if self._server and self._server.poll() is None:
            self._server.terminate()

    def _assicura_server(self) -> None:
        try:
            socket.create_connection(("127.0.0.1", PORTA_ADB), timeout=1).close()
            return
        except OSError:
            pass
        # Il disco D: ha un'etichetta di integrità bassa, quindi l'adb che sta lì non può
        # scrivere adb.log e il demone si ferma. Come processo figlio non usa quel file.
        self._server = subprocess.Popen(
            [self.adb, "nodaemon", "server"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=NIENTE_FINESTRA,
        )
        self._stop.wait(1.5)

    def _adb(self, *argomenti: str, scritto: str = "", timeout: float = 15) -> str:
        """Esegue adb. Ciò che è scritto a mano nella shell non finisce nei log di Android."""
        esito = subprocess.run(
            [self.adb, *argomenti],
            input=scritto,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=NIENTE_FINESTRA,
        )
        if esito.returncode:
            raise subprocess.SubprocessError(esito.stderr.strip() or "comando fallito")
        return esito.stdout

    def _se_si_puo(self, *argomenti: str) -> None:
        """Un comando che aiuta ma non è indispensabile: alcune marche, come Xiaomi, ne vietano parecchi ad adb."""
        try:
            self._adb(*argomenti)
        except subprocess.SubprocessError as errore:
            log.info("telefono: %s non riuscito: %s", argomenti[3], errore)

    def _sul_cavo(self) -> str | None:
        """Seriale del telefono collegato con il cavo. I collegamenti adb di rete si ignorano."""
        stati = {}
        for riga in self._adb("devices").splitlines()[1:]:
            parti = riga.split("\t")
            if len(parti) == 2 and ":" not in parti[0]:
                stati[parti[0]] = parti[1].strip()
        for seriale, stato in stati.items():
            if stato == "unauthorized" and self._stati.get(seriale) != stato:
                log.warning(tr("telefono: conferma il debug USB sullo schermo del telefono", "phone: allow USB debugging on the phone's screen"))
        self._stati = stati
        return next((s for s, stato in stati.items() if stato == "device"), None)

    def _abbina(self, seriale: str) -> bool:
        """Apre l'app e le consegna la chiave. Falso se l'app manca o è di una versione vecchia."""
        self._se_si_puo("-s", seriale, "shell", "input", "keyevent", "KEYCODE_WAKEUP")
        # Se l'app manca i telefoni recenti danno errore già qui: lo spiega l'avviso più sotto.
        self._se_si_puo("-s", seriale, "shell", "am", "start", "-n", f"{APP}/.MainActivity")
        # Solo adb può mandare questo messaggio, e lo riceve solo la nostra app.
        messaggio = f"am broadcast -n {APP}/.Abbinamento --es chiave {self.chiave.hex()}\n"
        esito = self._adb("-s", seriale, "shell", scritto=messaggio)
        if "result=1" not in esito:
            if self._avvisato != seriale:
                log.warning(
                    tr("telefono: installa l'app con adb install -r %s", "phone: install the app with adb install -r %s"),
                    Path("app/Pulsantiera.apk"),
                )
                self._avvisato = seriale
            return False
        self._salva()
        return True

    def _salva(self) -> None:
        FILE_WIFI.write_text(json.dumps({"chiave": self.chiave.hex(), "ip": self._ip}), encoding="utf-8")

    def _impara_rete(self, seriale: str) -> None:
        """Con il cavo attaccato si segna ogni tanto l'indirizzo Wi-Fi, per quando si stacca."""
        if not self.wifi or time.monotonic() < self._prossima_rete:
            return
        self._prossima_rete = time.monotonic() + 30
        # Con lo schermo spento da ore Android toglierebbe la rete all'app.
        self._se_si_puo("-s", seriale, "shell", "dumpsys", "deviceidle", "whitelist", f"+{APP}")
        rete = self._adb("-s", seriale, "shell", "ip", "-f", "inet", "addr", "show")
        trovato = WIFI.search(rete)
        if trovato and trovato[1] != self._ip:
            self._ip = trovato[1]
            self._salva()
            log.info(tr("telefono: Wi-Fi pronto, ora puoi staccare il cavo", "phone: Wi-Fi ready, you can now unplug the cable"))

    def _inoltro(self, seriale: str) -> int:
        """Porta locale di `adb forward` verso l'app, aperta se manca."""
        porta = None
        aperte = self._adb("forward", "--list")
        for di, locale in re.findall(rf"^(\S+) tcp:(\d+) localabstract:{CANALE}\s*$", aperte, re.M):
            if di == seriale and porta is None:
                porta = int(locale)
            else:  # di un altro collegamento o di un avvio precedente
                self._adb("-s", di, "forward", "--remove", f"tcp:{locale}")
        return porta or int(self._adb("-s", seriale, "forward", "tcp:0", f"localabstract:{CANALE}"))

    def _collega(self) -> None:
        cavo = self._sul_cavo() if self.adb else None
        if cavo != self._abbinato:
            self._abbinato = cavo if cavo and self._abbina(cavo) else None
        if self._abbinato:
            self._impara_rete(cavo)
            nuovo, via = ("127.0.0.1", self._inoltro(cavo)), "cavo"
        elif self.wifi and self._ip:
            nuovo, via = (self._ip, PORTA_WIFI), "Wi-Fi"
        else:
            nuovo = via = None
        if nuovo != self._indirizzo:
            self._indirizzo, self.via = nuovo, via
            self._cambia(nuovo)
            log.info("telefono: %s", f"via {via}" if via else "scollegato")
