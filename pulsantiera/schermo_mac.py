"""I monitor del Mac: dove stanno e come si riprendono, con ScreenCaptureKit."""

import threading

import objc
import Quartz
import ScreenCaptureKit as SCK
from CoreMedia import CMSampleBufferGetImageBuffer, CMTimeMake
from Foundation import NSObject
from libdispatch import dispatch_queue_create

from . import mac
from .lingua import tr

FPS = 30
ATTESA = 8  # secondi concessi a macOS per la prima immagine
PERMESSO = (  # nelle due lingue
    "Dai alla pulsantiera il permesso in Impostazioni di Sistema, Privacy e sicurezza, "
    "Registrazione schermo, poi riavviala",
    "Grant Pulsantiera the permission in System Settings, Privacy & Security, "
    "Screen Recording, then restart it",
)


def monitor_collegati() -> dict[str, tuple[int, int, int, int]]:
    """Nome e (x, y, larghezza, altezza) in punti di ogni monitor, con lati pari: prima il principale."""
    return {
        f"monitor-{numero}": (x, y, larghezza & ~1, altezza & ~1)
        for numero, (x, y, larghezza, altezza) in mac.schermi()
    }


class _Ricevitore(
    NSObject, protocols=[objc.protocolNamed("SCStreamOutput"), objc.protocolNamed("SCStreamDelegate")]
):
    def stream_didOutputSampleBuffer_ofType_(self, _flusso, campione, _tipo):
        immagine = CMSampleBufferGetImageBuffer(campione)
        if immagine is not None:  # None quando sullo schermo non è cambiato nulla
            self.arrivata(immagine)

    def stream_didStopWithError_(self, _flusso, errore):
        self.interrotta(errore)


def _aspetta(avvia) -> tuple:
    """Esegue una richiesta di macOS che risponde più tardi, e ne attende la risposta."""
    arrivata, risposta = threading.Event(), []

    def risponde(*valori):
        risposta.extend(valori)
        arrivata.set()

    avvia(risponde)
    if not arrivata.wait(ATTESA):
        raise OSError("macOS non risponde alla richiesta di riprendere lo schermo")
    return tuple(risposta)


class Foto:
    """Riprende un monitor, con il cursore. `indirizzo` è sempre l'immagine più recente."""

    def __init__(self, riquadro: tuple[int, int, int, int]):
        # Se il permesso manca, la prima volta macOS lo chiede.
        if not Quartz.CGPreflightScreenCaptureAccess() and not Quartz.CGRequestScreenCaptureAccess():
            raise PermissionError(tr(*PERMESSO))
        self.indirizzo = None
        self._numero = 0
        self._errore = None
        self._pronta = threading.Event()
        contenuto, errore = _aspetta(SCK.SCShareableContent.getShareableContentWithCompletionHandler_)
        if errore is not None:
            raise OSError(str(errore.localizedDescription()))
        numero = next((n for n, r in mac.schermi() if r[:2] == riquadro[:2]), None)
        monitor = next((d for d in contenuto.displays() if d.displayID() == numero), None)
        if monitor is None:
            raise OSError("il monitor non c'è più")

        forma = SCK.SCStreamConfiguration.alloc().init()
        forma.setWidth_(riquadro[2])
        forma.setHeight_(riquadro[3])
        forma.setPixelFormat_(Quartz.kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange)
        forma.setMinimumFrameInterval_(CMTimeMake(1, FPS))
        forma.setShowsCursor_(True)
        filtro = SCK.SCContentFilter.alloc().initWithDisplay_excludingWindows_(monitor, [])
        self._ricevitore = _Ricevitore.alloc().init()
        self._ricevitore.arrivata = self._arrivata
        self._ricevitore.interrotta = self._interrotta
        self._flusso = SCK.SCStream.alloc().initWithFilter_configuration_delegate_(filtro, forma, self._ricevitore)
        riuscito, errore = self._flusso.addStreamOutput_type_sampleHandlerQueue_error_(
            self._ricevitore, SCK.SCStreamOutputTypeScreen, dispatch_queue_create(b"pulsantiera.schermo", None), None
        )
        if not riuscito:
            raise OSError(str(errore))
        (errore,) = _aspetta(self._flusso.startCaptureWithCompletionHandler_)
        if errore is not None:
            raise OSError(str(errore.localizedDescription()))
        if not self._pronta.wait(ATTESA) or self._errore:
            self.chiudi()
            raise OSError(self._errore or "macOS non manda immagini dello schermo")

    def _arrivata(self, immagine) -> None:
        self.indirizzo = immagine
        self._numero += 1
        self._pronta.set()

    def _interrotta(self, errore) -> None:
        self._errore = str(errore.localizedDescription())
        self._pronta.set()

    def scatta(self) -> int:
        """Il numero dell'ultima immagine: cambia solo quando cambia lo schermo."""
        if self._errore:
            raise OSError(self._errore)
        return self._numero

    def chiudi(self) -> None:
        self._flusso.stopCaptureWithCompletionHandler_(lambda errore: None)
