"""Programmi installati, come li elenca il menu Start: da qui si creano i tasti nuovi."""

import os
import re

import comtypes.client

from . import loghi
from .com import thread_com

CARTELLA = "shell:AppsFolder\\"
# Voci del menu Start che non sono programmi da aprire.
SCARTI = re.compile(r"^https?:|uninst|disinstalla|^rimuovi |\breadme\b|\.(url|txt|html?|chm)$", re.I)


@thread_com("programmi")
def elenco() -> dict[str, dict]:
    """Identificativo -> nome, programma e processo, in ordine alfabetico."""
    voci = (
        comtypes.client.CreateObject("Shell.Application", dynamic=True)
        .NameSpace(CARTELLA.rstrip("\\"))
        .Items()
    )
    trovati = {}
    for i in range(voci.Count):
        voce = voci.Item(i)
        nome, id_ = voce.Name, voce.Path
        percorso = voce.ExtendedProperty("System.Link.TargetParsingPath") or ""
        if SCARTI.search(nome) or SCARTI.search(id_) or SCARTI.search(percorso):
            continue
        processo = os.path.basename(percorso) if percorso.lower().endswith(".exe") else None
        trovati[id_] = {"nome": nome, "programma": CARTELLA + id_, "processo": processo}
    return dict(sorted(trovati.items(), key=lambda v: v[1]["nome"].casefold()))


def per_il_telefono(programmi: dict[str, dict]) -> list[dict]:
    return [
        {"id": id_, "nome": p["nome"], "logo": loghi.prenota(p["programma"])}
        for id_, p in programmi.items()
    ]
