"""Spegnimento, riavvio, sospensione e schermo del PC."""

import ctypes
import ipaddress
import os
import socket
import subprocess
from ctypes import wintypes

import psutil

from .windows import user32

SHUTDOWN = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "shutdown.exe")
HWND_BROADCAST = 0xFFFF
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170

user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def _shutdown(opzione: str) -> None:
    # Con /t 0 e senza /f Windows non chiude a forza: se c'è un documento non salvato si
    # ferma e lo chiede. Con un tempo maggiore di zero /f sarebbe sottinteso.
    subprocess.run(
        [SHUTDOWN, opzione, "/t", "0"],
        check=True,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def _sospendi() -> None:
    if not ctypes.WinDLL("powrprof", use_last_error=True).SetSuspendState(False, False, False):
        raise ctypes.WinError(ctypes.get_last_error())


def _schermo() -> None:
    user32.PostMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2)


DOCUMENTI = "Se c'è un documento non salvato, Windows si ferma e te lo chiede."

# Nome in config.yaml -> (funzione, domanda sul telefono, nota). Senza domanda parte subito.
AZIONI = {
    "spegni": (lambda: _shutdown("/s"), "Spegnere il PC?", DOCUMENTI),
    "riavvia": (lambda: _shutdown("/r"), "Riavviare il PC?", DOCUMENTI),
    "sospendi": (_sospendi, "Mettere il PC in sospensione?", "I programmi restano aperti."),
    "schermo": (_schermo, None, None),
}


def esegui(cosa: str) -> None:
    AZIONI[cosa][0]()


def domanda(cosa: str | None) -> str | None:
    return AZIONI[cosa][1] if cosa else None


def nota(cosa: str | None) -> str | None:
    return AZIONI[cosa][2] if cosa else None


def indirizzo_mac(ip_telefono: str | None) -> str | None:
    """MAC della scheda sulla stessa rete del telefono, che gli serve per riaccendere il PC.

    Si parte dal telefono e non dalla rete predefinita, che con una VPN è un'altra.
    """
    if not ip_telefono:
        return None
    for indirizzi in psutil.net_if_addrs().values():
        for i in indirizzi:
            if i.family == socket.AF_INET and i.netmask:
                rete = ipaddress.ip_network(f"{i.address}/{i.netmask}", strict=False)
                if ipaddress.ip_address(ip_telefono) in rete:
                    mac = (a.address for a in indirizzi if a.family == psutil.AF_LINK)
                    return next(mac, None)
    return None
