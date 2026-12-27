"""Temperature del Mac: processore, disco e batteria."""

import platform

from . import sensori_mac
from .letture import scheda
from .lingua import tr

# Mac con processore Intel: vicino alla CPU, dentro, scheda grafica.
SMC_CPU, SMC_GPU = ("TC0P", "TC0D", "TC0E", "TC0F"), ("TG0P", "TG0D")
# Mac con processore Apple: CPU e scheda grafica stanno nello stesso chip.
CHIP = ("pACC", "eACC", "PMU tdie", "GPU MTR")


def _piu_caldo(letti: dict[str, float], *inizi: str) -> float | None:
    return max((g for nome, g in letti.items() if nome.startswith(inizi)), default=None)


def _smc(chiavi: tuple[str, ...]) -> float | None:
    letti = [g for g in map(sensori_mac.smc, chiavi) if g and 0 < g < 150]
    return max(letti, default=None)


def leggi() -> list[dict]:
    letti = sensori_mac.gradi()
    if platform.machine() == "arm64":
        chip = _piu_caldo(letti, *CHIP)
        dove = tr("CPU e grafica, punto più caldo", "CPU and graphics, hottest point")
        righe = [scheda("CPU", "cpu", chip, "" if chip is None else dove, 85, 100)]
    else:
        righe = [scheda("CPU", "cpu", _smc(SMC_CPU), "", 85, 100)]
        grafica = _smc(SMC_GPU)
        if grafica is not None:
            righe.append(scheda(tr("Scheda video", "Graphics card"), "gpu", grafica, "", 85, 100))
    disco, batteria = _piu_caldo(letti, "NAND"), _piu_caldo(letti, "gas gauge battery")
    if disco is not None:
        righe.append(scheda("SSD", "disco", disco, tr("disco interno", "internal drive"), 65, 80))
    if batteria is not None:
        righe.append(scheda(tr("Batteria", "Battery"), "avvia", batteria, tr("batteria del Mac", "Mac battery"), 40, 45))
    return righe
