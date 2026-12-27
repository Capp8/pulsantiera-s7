"""Le icone dei programmi, come le mostra il Finder."""

import io
import os

import objc
from AppKit import NSBitmapImageFileTypePNG, NSBitmapImageRep, NSWorkspace
from PIL import Image

LATO = 256


def immagine(programma: str) -> Image.Image:
    percorso = os.path.expanduser(programma)
    with objc.autorelease_pool():
        lavoro = NSWorkspace.sharedWorkspace()
        if not os.path.exists(percorso):  # solo il nome: "Safari"
            percorso = lavoro.fullPathForApplication_(programma)
        if not percorso:
            raise OSError("programma non trovato")
        icona = lavoro.iconForFile_(percorso)
        icona.setSize_((LATO, LATO))
        disegno, _ = icona.CGImageForProposedRect_context_hints_(None, None, None)
        punti = NSBitmapImageRep.alloc().initWithCGImage_(disegno)
        dati = bytes(punti.representationUsingType_properties_(NSBitmapImageFileTypePNG, {}))
    return Image.open(io.BytesIO(dati), formats=("PNG",)).convert("RGBA")
