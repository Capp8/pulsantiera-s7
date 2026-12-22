"""Icona vicino all'orologio: l'unico modo di vedere e chiudere il programma nascosto."""

import os
import webbrowser

import pystray
from PIL import Image, ImageDraw


def _disegno() -> Image.Image:
    immagine = Image.new("RGBA", (64, 64))
    penna = ImageDraw.Draw(immagine)
    penna.rounded_rectangle((0, 0, 63, 63), 14, fill="#1f2327")
    colori = ("#4c9bff", "#3ddc84", "#ffc233", "#ec4899")
    for i, colore in enumerate(colori):
        x, y = 13 + 21 * (i % 2), 13 + 21 * (i // 2)
        penna.rounded_rectangle((x, y, x + 16, y + 16), 4, fill=colore)
    return immagine


def mostra(indirizzo: str, file_config: str, esci) -> pystray.Icon:
    icona = pystray.Icon(
        "pulsantiera",
        _disegno(),
        "Pulsantiera S7",
        pystray.Menu(
            pystray.MenuItem("Apri sul PC", lambda: webbrowser.open(indirizzo), default=True),
            pystray.MenuItem("Modifica i tasti", lambda: os.startfile(file_config, "edit")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Esci", esci),
        ),
    )
    icona.run_detached()
    return icona
