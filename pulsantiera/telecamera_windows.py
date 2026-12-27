"""Il permesso di usare la telecamera, come in Impostazioni di Windows."""

import winreg

# Gli stessi permessi di Impostazioni > Privacy > Fotocamera, per l'utente corrente:
# le app dello Store e i programmi desktop.
_WEBCAM = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
_CHIAVI_WEBCAM = (_WEBCAM, _WEBCAM + r"\NonPackaged")


def accesa() -> bool:
    for chiave in _CHIAVI_WEBCAM:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chiave) as aperta:
                if winreg.QueryValueEx(aperta, "Value")[0] == "Allow":
                    return True
        except FileNotFoundError:
            return True  # mai impostato: Windows la lascia usare
    return False


def accendi(acceso: bool) -> None:
    for chiave in _CHIAVI_WEBCAM:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, chiave, access=winreg.KEY_SET_VALUE
        ) as aperta:
            winreg.SetValueEx(aperta, "Value", 0, winreg.REG_SZ, "Allow" if acceso else "Deny")
