"""Icona vicino all'orologio: l'unico modo di vedere e chiudere il programma nascosto."""

import signal
import threading
import webbrowser

import pystray
from PIL import Image, ImageDraw

from . import COMPUTER, MAC
from .lingua import tr
from .piattaforma import scrivania


def _disegno() -> Image.Image:
    immagine = Image.new("RGBA", (64, 64))
    penna = ImageDraw.Draw(immagine)
    penna.rounded_rectangle((0, 0, 63, 63), 14, fill="#1f2327")
    colori = ("#4c9bff", "#3ddc84", "#ffc233", "#ec4899")
    for i, colore in enumerate(colori):
        x, y = 13 + 21 * (i % 2), 13 + 21 * (i // 2)
        penna.rounded_rectangle((x, y, x + 16, y + 16), 4, fill=colore)
    return immagine


_aperta: pystray.Icon | None = None


def aggiorna() -> None:
    """Cambiata la lingua, il menu va riscritto."""
    if _aperta:
        _aperta.update_menu()


def _icona(indirizzo: str, file_config: str, esci) -> pystray.Icon:
    global _aperta
    _aperta = pystray.Icon(
        "pulsantiera",
        _disegno(),
        "Pulsantiera",
        pystray.Menu(
            pystray.MenuItem(
                lambda _: tr(f"Apri sul {COMPUTER}", f"Open on the {COMPUTER}"),
                lambda: webbrowser.open(indirizzo),
                default=True,
            ),
            pystray.MenuItem(
                lambda _: tr("Modifica i tasti", "Edit the buttons"),
                lambda: scrivania.modifica_testo(file_config),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _: tr("Esci", "Exit"), esci),
        ),
    )
    return _aperta


def esegui(servizio, indirizzo: str, file_config: str, esci) -> None:
    """Fa lavorare il servizio, con l'icona accanto all'orologio finché dura."""
    if MAC:
        _esegui_su_mac(servizio, indirizzo, file_config, esci)
        return
    icona = _icona(indirizzo, file_config, esci)
    icona.run_detached()
    try:
        servizio()
    finally:
        icona.stop()


def _esegui_su_mac(servizio, indirizzo: str, file_config: str, esci) -> None:
    """Su macOS le icone vivono solo nel thread principale: il servizio lavora in un altro."""
    from AppKit import NSApplication, NSApplicationActivationPolicyAccessory
    from PyObjCTools import AppHelper, MachSignals

    # Solo accanto all'orologio, non anche nel Dock.
    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    icona = _icona(indirizzo, file_config, esci)

    def lavora() -> None:
        try:
            servizio()
        finally:
            icona.stop()

    lavoro = threading.Thread(target=lavora, name="servizio")

    def ascolta_segnali() -> None:
        # Ctrl+C e la fine della sessione: pystray chiuderebbe di colpo, senza fermare il servizio.
        for segnale in (signal.SIGINT, signal.SIGTERM):
            MachSignals.signal(segnale, lambda _: esci())

    def pronta(_) -> None:
        icona.visible = True
        lavoro.start()
        AppHelper.callAfter(ascolta_segnali)

    try:
        icona.run(pronta)
    finally:
        esci()
        if lavoro.ident:
            lavoro.join()
