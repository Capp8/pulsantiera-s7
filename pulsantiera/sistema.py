"""Spegnimento, riavvio, sospensione e schermo del PC."""

import ipaddress
import socket

import psutil

from . import COMPUTER, MAC
from .lingua import tr
from .piattaforma import energia

DOCUMENTI = (
    f"Se c'è un documento non salvato, {'il Mac' if MAC else 'Windows'} si ferma e te lo chiede.",
    f"If a document is not saved, {'the Mac' if MAC else 'Windows'} stops and asks you.",
)

# Nome in config.yaml -> (funzione, domanda sul telefono, nota), i testi nelle due lingue. Senza domanda parte subito.
AZIONI = {
    "spegni": (energia.spegni, (f"Spegnere il {COMPUTER}?", f"Shut down the {COMPUTER}?"), DOCUMENTI),
    "riavvia": (energia.riavvia, (f"Riavviare il {COMPUTER}?", f"Restart the {COMPUTER}?"), DOCUMENTI),
    "sospendi": (
        energia.sospendi,
        (f"Mettere il {COMPUTER} in sospensione?", f"Put the {COMPUTER} to sleep?"),
        ("I programmi restano aperti.", "Your apps stay open."),
    ),
    "schermo": (energia.schermo, None, None),
}


def esegui(cosa: str) -> None:
    AZIONI[cosa][0]()


def domanda(cosa: str | None) -> str | None:
    return tr(*AZIONI[cosa][1]) if cosa and AZIONI[cosa][1] else None


def nota(cosa: str | None) -> str | None:
    return tr(*AZIONI[cosa][2]) if cosa and AZIONI[cosa][2] else None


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
