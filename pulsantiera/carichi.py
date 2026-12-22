"""Quanto lavora il PC: carico di CPU e scheda video, memoria libera e watt.

I watt sono quelli misurati dai sensori di CPU e scheda video. Il consumo alla presa
(alimentatore, dischi, scheda madre, monitor) non lo misura nessun sensore del PC.
"""

import struct

import psutil

from . import temperature

POSIZIONE_WATT = 3204  # fPower in CoreTempSharedDataEx


def watt_cpu(dati: bytes | None) -> float | None:
    if not dati or not dati[2687]:  # Core Temp chiuso, o CPU senza questa misura
        return None
    return struct.unpack_from("<f", dati, POSIZIONE_WATT)[0] or None


def gb(byte: float) -> str:
    return f"{byte / 2**30:.1f}".replace(".", ",")


def indicatore(id_, nome, icona, percento, valore, unita, dettaglio) -> dict:
    return {
        "id": id_, "nome": nome, "icona": icona, "percento": percento,
        "valore": valore, "unita": unita, "dettaglio": dettaglio,
    }  # fmt: skip


def leggi() -> list[dict]:
    cpu = round(psutil.cpu_percent())
    w_cpu = watt_cpu(temperature.memoria_core_temp())
    ram = psutil.virtual_memory()
    righe = [
        indicatore("cpu", "CPU", "cpu", cpu, str(cpu), "%", _watt(w_cpu)),
        indicatore(
            "ram", "RAM libera", "ram", round(ram.percent), gb(ram.available), "GB",
            f"su {gb(ram.total)} · usata {ram.percent:.0f}%",
        ),
    ]  # fmt: skip

    gpu = temperature.leggi_amd()
    w_gpu = None
    if gpu:
        w_gpu = gpu.sensori.get(temperature.WATT_GPU)
        carico = gpu.sensori.get(temperature.CARICO_GPU)
        memoria = f"memoria {gb(gpu.usata * 2**20)} di {gb(gpu.totale * 2**20)} GB"
        righe.insert(
            1,
            indicatore(
                "gpu", "Scheda video", "gpu", carico, "n.d." if carico is None else str(carico),
                "" if carico is None else "%", f"{_watt(w_gpu)} · {memoria}",
            ),
        )  # fmt: skip
    misurati = [w for w in (w_cpu, w_gpu) if w is not None]
    if misurati:
        nomi = " + ".join(n for n, w in (("CPU", w_cpu), ("scheda video", w_gpu)) if w is not None)
        righe.append(
            indicatore("watt", "Consumo", "avvia", None, str(round(sum(misurati))), "W", nomi)
        )
    return righe


def _watt(valore: float | None) -> str:
    return "watt n.d." if valore is None else f"{valore:.0f} W"
