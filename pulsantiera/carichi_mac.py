"""Quanto lavora il Mac: carico di CPU e scheda grafica, memoria libera e watt."""

import psutil

from . import sensori_mac
from .letture import indicatore, indicatore_ram


def leggi() -> list[dict]:
    cpu = round(psutil.cpu_percent())
    righe = [indicatore("cpu", "CPU", "cpu", cpu, str(cpu), "%", f"{psutil.cpu_count()} core")]
    gpu = sensori_mac.carico_gpu()
    if gpu is not None:
        righe.append(indicatore("gpu", "Scheda video", "gpu", gpu, str(gpu), "%", ""))
    righe.append(indicatore_ram(psutil.virtual_memory()))
    watt = sensori_mac.smc("PSTR")
    if watt:
        righe.append(indicatore("watt", "Consumo", "avvia", None, str(round(watt)), "W", "tutto il Mac"))
    return righe
