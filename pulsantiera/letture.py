"""La forma delle letture mandate al telefono, uguale per tutti i sistemi."""

from .lingua import tr


def scheda(nome, icona, gradi, dettaglio="", caldo=70, critico=85) -> dict:
    stato = "assente"
    if gradi is not None:
        stato = "critico" if gradi >= critico else "caldo" if gradi >= caldo else "normale"
        gradi = round(gradi)
    return {"nome": nome, "icona": icona, "gradi": gradi, "dettaglio": dettaglio, "stato": stato}


def gb(byte: float) -> str:
    return f"{byte / 2**30:.1f}".replace(".", tr(",", "."))


def indicatore(id_, nome, icona, percento, valore, unita, dettaglio) -> dict:
    return {
        "id": id_, "nome": nome, "icona": icona, "percento": percento,
        "valore": valore, "unita": unita, "dettaglio": dettaglio,
    }  # fmt: skip


def indicatore_ram(ram) -> dict:
    return indicatore(
        "ram", tr("RAM libera", "Free RAM"), "ram", round(ram.percent), gb(ram.available), "GB",
        tr(f"su {gb(ram.total)} · usata {ram.percent:.0f}%", f"of {gb(ram.total)} · {ram.percent:.0f}% used"),
    )  # fmt: skip
