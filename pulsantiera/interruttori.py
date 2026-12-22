"""Tasti acceso/spento: telecamera, microfono e audio."""

import winreg

from . import audio

# Gli stessi permessi di Impostazioni > Privacy > Fotocamera, per l'utente corrente:
# le app dello Store e i programmi desktop.
_WEBCAM = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
_CHIAVI_WEBCAM = (_WEBCAM, _WEBCAM + r"\NonPackaged")


def _telecamera_accesa() -> bool:
    for chiave in _CHIAVI_WEBCAM:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chiave) as aperta:
                if winreg.QueryValueEx(aperta, "Value")[0] == "Allow":
                    return True
        except FileNotFoundError:
            return True  # mai impostato: Windows la lascia usare
    return False


def _accendi_telecamera(accesa: bool) -> None:
    for chiave in _CHIAVI_WEBCAM:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, chiave, access=winreg.KEY_SET_VALUE
        ) as aperta:
            winreg.SetValueEx(aperta, "Value", 0, winreg.REG_SZ, "Allow" if accesa else "Deny")


_INTERRUTTORI = {
    "telecamera": (_telecamera_accesa, _accendi_telecamera),
    "microfono": (audio.microfono_acceso, audio.accendi_microfono),
    "audio": (audio.audio_acceso, audio.accendi_audio),
}
NOMI = tuple(_INTERRUTTORI)


def acceso(nome: str) -> bool | None:
    """Vero, falso, o None se il dispositivo non c'è."""
    return _INTERRUTTORI[nome][0]()


def commuta(nome: str) -> None:
    ora = acceso(nome)
    if ora is None:
        raise OSError("dispositivo non trovato")
    _INTERRUTTORI[nome][1](not ora)
