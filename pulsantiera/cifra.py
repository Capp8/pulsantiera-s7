"""Cifratura fra PC e telefono: AES-256-GCM con una chiave scambiata attraverso il cavo.

Ogni canale ha chiavi proprie, ricavate da numeri casuali scelti da entrambi: un canale
registrato non si può riusare. Chi non ha la chiave non legge, non modifica e non può
spacciarsi per il telefono o per il PC. Lo stesso formato è in Cifra.kt.
"""

import asyncio
import hmac

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

CASUALE = 16  # byte casuali scelti da ciascuno all'apertura di un canale
PEZZO = 65536
_SIGILLO = 16


class Falso(OSError):
    """Dati non scritti da chi ha la chiave."""


class Verso:
    """Una direzione del canale: ogni pezzo ha il suo numero, quindi l'ordine non si altera."""

    def __init__(self, chiave: bytes):
        self._aes = AESGCM(chiave)
        self._numero = 0

    def _nonce(self) -> bytes:
        self._numero += 1
        return self._numero.to_bytes(12, "big")

    def chiudi(self, dati: bytes) -> bytes:
        cifrati = self._aes.encrypt(self._nonce(), dati, None)
        return len(cifrati).to_bytes(4, "big") + cifrati

    async def leggi(self, lettore: asyncio.StreamReader) -> bytes:
        quanti = int.from_bytes(await lettore.readexactly(4), "big")
        if not _SIGILLO <= quanti <= PEZZO + _SIGILLO:
            raise Falso("pezzo di misura sbagliata")
        try:
            return self._aes.decrypt(self._nonce(), await lettore.readexactly(quanti), None)
        except InvalidTag:
            raise Falso("chiave diversa o dati alterati") from None


def versi(segreto: bytes, dal_telefono: bytes, dal_pc: bytes) -> tuple[Verso, Verso]:
    """(verso il telefono, dal telefono) per un canale."""
    return tuple(
        Verso(hmac.digest(segreto, nome + dal_telefono + dal_pc, "sha256"))
        for nome in (b"pc", b"telefono")
    )
