"""Comprime in H.264 con VideoToolbox, il codificatore di macOS, senza librerie in più.

Un fotogramma per ogni fotogramma, nello stesso formato di h264.py: ogni pezzo comincia con
00 00 00 01 e quelli completi portano con sé i parametri del video.
"""

import warnings

import objc
from CoreMedia import (
    CMBlockBufferCopyDataBytes,
    CMBlockBufferGetDataLength,
    CMFormatDescriptionGetExtension,
    CMSampleBufferGetDataBuffer,
    CMSampleBufferGetFormatDescription,
    CMTimeMake,
    kCMFormatDescriptionExtension_SampleDescriptionExtensionAtoms,
    kCMTimeInvalid,
    kCMVideoCodecType_H264,
)
from VideoToolbox import (
    VTCompressionSessionCompleteFrames,
    VTCompressionSessionCreate,
    VTCompressionSessionEncodeFrameWithOutputHandler,
    VTCompressionSessionInvalidate,
    VTSessionSetProperty,
    kVTCompressionPropertyKey_AllowFrameReordering,
    kVTCompressionPropertyKey_AverageBitRate,
    kVTCompressionPropertyKey_ExpectedFrameRate,
    kVTCompressionPropertyKey_MaxKeyFrameInterval,
    kVTCompressionPropertyKey_ProfileLevel,
    kVTCompressionPropertyKey_RealTime,
    kVTProfileLevel_H264_Baseline_AutoLevel,
)

INIZIO = b"\0\0\0\1"
COMPLETO = 5  # il tipo dei pezzi da cui un decodificatore può partire


def _controlla(esito: int) -> None:
    if esito:
        raise OSError(f"codificatore video: errore {esito}")


def parametri(avcc: bytes) -> list[bytes]:
    """I parametri del video (SPS e PPS) dalla descrizione "avcC" che macOS mette accanto alle immagini."""
    trovati, dove = [], 5
    for maschera in (0x1F, 0xFF):
        quanti = avcc[dove] & maschera
        dove += 1
        for _ in range(quanti):
            lungo = int.from_bytes(avcc[dove : dove + 2], "big")
            trovati.append(avcc[dove + 2 : dove + 2 + lungo])
            dove += 2 + lungo
    return trovati


def con_inizi(dati: bytes, prima: list[bytes]) -> bytes:
    """Da "lunghezza e pezzo", come scrive macOS, a "inizio e pezzo", come legge Android."""
    pezzi, dove = [], 0
    while dove + 4 <= len(dati):
        lungo = int.from_bytes(dati[dove : dove + 4], "big")
        pezzi.append(dati[dove + 4 : dove + 4 + lungo])
        dove += 4 + lungo
    if any(p and p[0] & 0x1F == COMPLETO for p in pezzi):
        pezzi = prima + pezzi
    return b"".join(INIZIO + p for p in pezzi)


class Codificatore:
    def __init__(self, larghezza: int, altezza: int, fps: int = 30, bit_al_secondo: int = 8_000_000):
        self._fps, self._numero = fps, 0
        with warnings.catch_warnings(action="ignore", category=objc.ObjCPointerWarning):
            esito, self._sessione = VTCompressionSessionCreate(
                None, larghezza, altezza, kCMVideoCodecType_H264, None, None, None, None, None, None
            )
        _controlla(esito)
        # PyObjC la dà come puntatore, ma per le proprietà vuole un oggetto.
        sessione = objc.objc_object(c_void_p=self._sessione.pointerAsInteger)
        for chiave, valore in (
            (kVTCompressionPropertyKey_RealTime, True),
            (kVTCompressionPropertyKey_ProfileLevel, kVTProfileLevel_H264_Baseline_AutoLevel),
            (kVTCompressionPropertyKey_AllowFrameReordering, False),
            (kVTCompressionPropertyKey_AverageBitRate, bit_al_secondo),
            (kVTCompressionPropertyKey_ExpectedFrameRate, fps),
            (kVTCompressionPropertyKey_MaxKeyFrameInterval, fps * 10),
        ):
            _controlla(VTSessionSetProperty(sessione, chiave, valore))

    def comprimi(self, immagine) -> bytes:
        """Comprime una CVPixelBuffer, quella che arriva dalla cattura dello schermo."""
        pronti = []

        def pronto(esito, _segni, campione):
            pronti.append((esito, campione))

        with objc.autorelease_pool():
            esito, _ = VTCompressionSessionEncodeFrameWithOutputHandler(
                self._sessione, immagine, CMTimeMake(self._numero, self._fps), kCMTimeInvalid, None, None, pronto
            )
            _controlla(esito)
            self._numero += 1
            _controlla(VTCompressionSessionCompleteFrames(self._sessione, kCMTimeInvalid))
            uscita = b""
            for esito, campione in pronti:
                _controlla(esito)
                if campione is not None:  # None se il codificatore ha saltato il fotogramma
                    uscita += self._leggi(campione)
        return uscita

    @staticmethod
    def _leggi(campione) -> bytes:
        blocco = CMSampleBufferGetDataBuffer(campione)
        esito, dati = CMBlockBufferCopyDataBytes(blocco, 0, CMBlockBufferGetDataLength(blocco), None)
        _controlla(esito)
        descrizioni = CMFormatDescriptionGetExtension(
            CMSampleBufferGetFormatDescription(campione),
            kCMFormatDescriptionExtension_SampleDescriptionExtensionAtoms,
        )
        return con_inizi(bytes(dati), parametri(bytes(descrizioni["avcC"])))

    def chiudi(self) -> None:
        VTCompressionSessionInvalidate(self._sessione)
