"""Spegnimento, riavvio, sospensione e schermo del PC."""

import ipaddress
import socket

import psutil

from . import COMPUTER, MAC
from .piattaforma import energia

DOCUMENTI = f"Se c'è un documento non salvato, {'il Mac' if MAC else 'Windows'} si ferma e te lo chiede."

# Nome in config.yaml -> (funzione, domanda sul telefono, nota). Senza domanda parte subito.
AZIONI = {
    "spegni": (energia.spegni, f"Spegnere il {COMPUTER}?", DOCUMENTI),
    "riavvia": (energia.riavvia, f"Riavviare il {COMPUTER}?", DOCUMENTI),
    "sospendi": (energia.sospendi, f"Mettere il {COMPUTER} in sospensione?", "I programmi restano aperti."),
    "schermo": (energia.schermo, None, None),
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
