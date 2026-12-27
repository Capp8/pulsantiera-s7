"""Spegnimento, riavvio, sospensione e schermo del PC, con i comandi di Windows."""

import ctypes
import os
import subprocess
from ctypes import wintypes

from .windows import user32

SHUTDOWN = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "shutdown.exe")
HWND_BROADCAST = 0xFFFF
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170

user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def _shutdown(opzione: str) -> None:
    # Con /t 0 e senza /f Windows non chiude a forza: se c'è un documento non salvato si
    # ferma e lo chiede. Con un tempo maggiore di zero /f sarebbe sottinteso.
    subprocess.run(
        [SHUTDOWN, opzione, "/t", "0"],
        check=True,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def spegni() -> None:
    _shutdown("/s")


def riavvia() -> None:
    _shutdown("/r")


def sospendi() -> None:
    if not ctypes.WinDLL("powrprof", use_last_error=True).SetSuspendState(False, False, False):
        raise ctypes.WinError(ctypes.get_last_error())


def schermo() -> None:
    user32.PostMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2)
