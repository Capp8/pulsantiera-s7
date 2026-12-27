"""Sceglie i pezzi che parlano con il sistema: gli stessi nomi, per Windows o per macOS.

Il resto del programma li prende da qui e non sa su quale computer gira. Ogni modulo per macOS
finisce in _mac e offre le stesse funzioni di quello per Windows.
"""

from . import MAC

if MAC:
    from . import audio_mac as audio
    from . import carichi_mac as carichi
    from . import energia_mac as energia
    from . import mac as scrivania
    from . import programmi_mac as programmi
    from . import schede_mac as schede
    from . import schermo_virtuale_mac as schermo_virtuale
    from . import temperature_mac as temperature
    from .h264_mac import Codificatore
    from .schermo_mac import Foto, monitor_collegati
    from .tocco_mac import inietta
else:
    from . import audio, carichi, energia, programmi, schede, schermo_virtuale, temperature
    from . import windows as scrivania
    from .h264 import Codificatore
    from .schermo_windows import Foto, monitor_collegati
    from .tocco_windows import inietta

__all__ = [
    "Codificatore", "Foto", "audio", "carichi", "energia", "inietta", "monitor_collegati", "programmi",
    "schede", "schermo_virtuale", "scrivania", "temperature",
]  # fmt: skip
