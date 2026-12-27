"""Avvisi e domande di Claude Code, portati sul telefono.

Claude Code chiama /claude con un hook a ogni avviso, a fine lavoro e quando fa una domanda.
Alle domande si risponde dal telefono; se nessuno risponde in tempo tornano sul PC. Le
richieste di permesso si vedono soltanto: si approvano in Claude, mai da qui.
"""

import asyncio
import json
import secrets
import time
from collections import deque
from pathlib import Path

from . import MAC
from .lingua import tr
from .piattaforma import scrivania

PROGRAMMA = "Claude" if MAC else "shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude"
PROCESSO = "Claude.exe"
INTESTAZIONE = "x-pulsantiera"
ATTESE = (0, 30, 60, 300)  # secondi in cui una domanda resta sul telefono; 0 mai
MASSIMO_TESTO = 600


def _taglia(testo, massimo: int = MASSIMO_TESTO) -> str:
    testo = testo.strip() if isinstance(testo, str) else ""
    return testo if len(testo) <= massimo else testo[: massimo - 1].rstrip() + "…"


class Claude:
    def __init__(self, file: Path):
        self._file = file
        try:
            dati = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            dati = {}
        # Sempre la stessa: è scritta anche nelle impostazioni di Claude Code.
        self.chiave: str = dati.get("chiave") or secrets.token_urlsafe(32)
        self.attesa: int = dati.get("attesa") if dati.get("attesa") in ATTESE else 60
        self.avvisi: deque[dict] = deque(maxlen=30)
        self._domande: dict[int, tuple[dict, asyncio.Future]] = {}
        self._numero = 0
        if not dati.get("chiave"):
            self._salva()

    def _salva(self) -> None:
        self._file.write_text(
            json.dumps({"chiave": self.chiave, "attesa": self.attesa}), encoding="utf-8"
        )

    def stato(self) -> dict:
        domanda = next((d for d, _ in self._domande.values()), None)
        return {
            "tipo": "claude", "avvisi": list(self.avvisi), "domanda": domanda,
            "attesa": self.attesa,
        }  # fmt: skip

    def _nuovo(self, evento: dict, tipo: str, titolo: str, testo: str) -> dict:
        self._numero += 1
        cartella = evento.get("cwd")
        return {
            "id": self._numero, "tipo": tipo, "titolo": titolo, "testo": _taglia(testo),
            "progetto": Path(cartella).name if isinstance(cartella, str) else "",
            "ora": time.strftime("%H:%M"),
        }  # fmt: skip

    async def ricevi(self, evento: dict, avvisa, c_e_ancora) -> dict:
        """Tratta un evento di Claude Code e restituisce la risposta per l'hook.

        avvisa() aggiorna i telefoni; c_e_ancora() dice se vale la pena di aspettare.
        """
        nome = evento.get("hook_event_name")
        if nome == "Notification":
            tipo = evento.get("notification_type")
            permesso = tipo == "permission_prompt"
            titolo = tr("Serve un permesso sul PC", "Permission needed on the PC") if permesso else tr("Claude ti aspetta", "Claude is waiting for you")
            self.avvisi.appendleft(
                self._nuovo(evento, "permesso" if permesso else "avviso", titolo, evento.get("message"))
            )
        elif nome == "Stop":
            testo = evento.get("last_assistant_message")
            self.avvisi.appendleft(self._nuovo(evento, "finito", tr("Claude ha finito", "Claude has finished"), testo))
        elif nome == "PreToolUse" and evento.get("tool_name") == "AskUserQuestion":
            return await self._domanda(evento, avvisa, c_e_ancora)
        else:
            return {}
        await avvisa()
        return {}

    async def _domanda(self, evento: dict, avvisa, c_e_ancora) -> dict:
        ingresso = evento.get("tool_input")
        domande = ingresso.get("questions") if isinstance(ingresso, dict) else None
        if not self.attesa or not domande or not await c_e_ancora():
            return {}
        voce = self._nuovo(evento, "domanda", tr("Claude ti fa una domanda", "Claude has a question"), "")
        voce["secondi"] = self.attesa
        voce["domande"] = [
            {
                "testo": d["question"],
                "titolo": d.get("header", ""),
                "piu": d.get("multiSelect") is True,
                "scelte": [
                    {"nome": o["label"], "spiega": o.get("description", "")}
                    for o in d.get("options", [])
                ],
            }
            for d in domande
        ]
        futuro = asyncio.get_running_loop().create_future()
        self._domande[voce["id"]] = (voce, futuro)
        fine = time.monotonic() + self.attesa
        try:
            await avvisa()
            while time.monotonic() < fine and not futuro.done() and await c_e_ancora():
                await asyncio.wait({futuro}, timeout=1)
        finally:
            del self._domande[voce["id"]]
            await avvisa()
        risposte = futuro.result() if futuro.done() else None
        if not risposte:
            return {}  # Claude mostra la domanda sul PC, come sempre
        testi = [d["question"] for d in domande]
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
                "updatedInput": {**ingresso, "answers": dict(zip(testi, risposte, strict=True))},
            }
        }

    def rispondi(self, id_, risposte) -> None:
        """Risposte nell'ordine delle domande; None le lascia al PC."""
        voce, futuro = self._domande.get(id_, (None, None)) if type(id_) is int else (None, None)
        if not futuro or futuro.done():
            return
        if risposte is None:
            futuro.set_result(None)
        elif (
            isinstance(risposte, list)
            and len(risposte) == len(voce["domande"])
            and all(isinstance(r, str) and 0 < len(r.strip()) <= 1000 for r in risposte)
        ):
            futuro.set_result([r.strip() for r in risposte])

    def scegli_attesa(self, secondi) -> None:
        if type(secondi) is int and secondi in ATTESE:
            self.attesa = secondi
            self._salva()


def apri() -> None:
    scrivania.apri(PROGRAMMA, PROCESSO)
