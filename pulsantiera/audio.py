"""Audio e microfono del PC, e volume di ogni applicazione su ogni uscita."""

import ctypes
import hashlib
from ctypes import wintypes
from pathlib import Path

import psutil
from comtypes import CLSCTX_ALL, COMError
from pycaw.api.audiopolicy import (
    IAudioSessionControl2,
    IAudioSessionManager2,
    ISimpleAudioVolume,
)
from pycaw.api.endpointvolume import IAudioEndpointVolume
from pycaw.constants import DEVICE_STATE, EDataFlow, ERole
from pycaw.utils import AudioUtilities

from . import loghi, windows
from .com import nel_thread_com
from .loghi_windows import nome_qui

SESSIONE_SCADUTA = 2
_version = ctypes.WinDLL("version")

# Ciò che il telefono può regolare: id -> controlli, rifatto a ogni lettura.
_regolabili: dict[str, list] = {}
_nomi_uscite: dict[str, str] = {}
_nomi_programmi: dict[str, str] = {}


def _id(*parti: str) -> str:
    return hashlib.sha1("|".join(parti).encode()).hexdigest()[:12]


def _dispositivi(flusso: EDataFlow) -> list:
    elenco = AudioUtilities.GetDeviceEnumerator().EnumAudioEndpoints(
        flusso.value, DEVICE_STATE.ACTIVE.value
    )
    return [elenco.Item(i) for i in range(elenco.GetCount())]


def _volume(dispositivo):
    # QueryInterface e non cast: cast non conta il riferimento e lo libererebbe due volte.
    interfaccia = dispositivo.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interfaccia.QueryInterface(IAudioEndpointVolume)


def _uscita_predefinita():
    try:
        return AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(
            EDataFlow.eRender.value, ERole.eMultimedia.value
        )
    except COMError:  # nessuna uscita collegata
        return None


def _nome_uscita(dispositivo) -> str:
    id_ = dispositivo.GetId()
    if id_ not in _nomi_uscite:
        nome = AudioUtilities.CreateDevice(dispositivo).FriendlyName or "Uscita"
        # "Senheiser (High Definition Audio Device)" -> "Senheiser"
        _nomi_uscite[id_] = nome.split(" (")[0].strip()
    return _nomi_uscite[id_]


def _nome_programma(percorso: str) -> str:
    """La descrizione scritta nell'eseguibile ("Google Chrome"), o il nome del file."""
    if percorso not in _nomi_programmi and percorso.startswith("shell:"):
        _nomi_programmi[percorso] = nome_qui(percorso)
    if percorso not in _nomi_programmi:
        nome = ""
        misura = _version.GetFileVersionInfoSizeW(percorso, None)
        if misura:
            dati = ctypes.create_string_buffer(misura)
            valore, lunga = ctypes.c_void_p(), wintypes.UINT()
            _version.GetFileVersionInfoW(percorso, 0, misura, dati)
            if (
                _version.VerQueryValueW(
                    dati, "\\VarFileInfo\\Translation", ctypes.byref(valore), ctypes.byref(lunga)
                )
                and lunga.value >= 4
            ):
                lingua, codifica = (ctypes.c_uint16 * 2).from_address(valore.value)
                chiave = f"\\StringFileInfo\\{lingua:04x}{codifica:04x}\\FileDescription"
                if (
                    _version.VerQueryValueW(dati, chiave, ctypes.byref(valore), ctypes.byref(lunga))
                    and lunga.value
                ):
                    nome = ctypes.wstring_at(valore.value).strip()
        _nomi_programmi[percorso] = nome or Path(percorso).stem
    return _nomi_programmi[percorso]


def _programma(pid: int) -> str:
    """Eseguibile del programma, o "shell:AppsFolder\\..." per le app dello Store.

    Chi usa WebView2 suona da un processo figlio: si risale all'app che lo contiene.
    """
    processo = psutil.Process(pid)
    while processo.name().lower() == "msedgewebview2.exe":
        genitore = processo.parent()
        if genitore is None:
            break
        processo = genitore
    app = windows.app_dello_store(processo.pid)
    return f"shell:AppsFolder\\{app}" if app else processo.exe()


def _riga_uscita(dispositivo, predefinita: bool) -> dict:
    id_ = _id("uscita", dispositivo.GetId())
    volume = _volume(dispositivo)
    _regolabili[id_] = [volume]
    return {
        "id": id_,
        "nome": _nome_uscita(dispositivo),
        "dove": "uscita principale" if predefinita else "uscita",
        "logo": None,
        "livello": round(volume.GetMasterVolumeLevelScalar() * 100),
        "muto": bool(volume.GetMute()),
    }


def _righe_programmi(dispositivo) -> list[dict]:
    interfaccia = dispositivo.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None)
    gestore = interfaccia.QueryInterface(IAudioSessionManager2)
    sessioni = gestore.GetSessionEnumerator()
    righe: dict[str, dict] = {}
    for i in range(sessioni.GetCount()):
        try:
            controllo = sessioni.GetSession(i).QueryInterface(IAudioSessionControl2)
            if controllo.GetState() == SESSIONE_SCADUTA:
                continue
            pid = controllo.GetProcessId()
            if controllo.IsSystemSoundsSession() == 0 or not pid:
                percorso, nome = "", "Suoni di sistema"
            else:
                percorso = _programma(pid)
                nome = _nome_programma(percorso)
            volume = controllo.QueryInterface(ISimpleAudioVolume)
            id_ = _id(dispositivo.GetId(), percorso)
            if id_ in righe:  # più sessioni dello stesso programma: un solo cursore
                _regolabili[id_].append(volume)
                continue
            _regolabili[id_] = [volume]
            righe[id_] = {
                "id": id_,
                "nome": nome,
                "dove": _nome_uscita(dispositivo),
                "logo": loghi.logo_qui(percorso) if percorso else None,
                "livello": round(volume.GetMasterVolume() * 100),
                "muto": bool(volume.GetMute()),
            }
        except (COMError, psutil.Error, OSError):
            continue  # programma chiuso o protetto mentre lo si leggeva
    return list(righe.values())


@nel_thread_com
def leggi_volumi() -> list[dict]:
    """Le uscite in uso, poi i programmi che stanno usando l'audio."""
    _regolabili.clear()
    predefinita = _uscita_predefinita()
    id_predefinita = predefinita.GetId() if predefinita else None
    uscite, programmi = [], []
    for dispositivo in _dispositivi(EDataFlow.eRender):
        try:
            principale = dispositivo.GetId() == id_predefinita
            righe = _righe_programmi(dispositivo)
            suoi = [r for r in righe if r["logo"] or r["nome"] != "Suoni di sistema"]
            # Le uscite inutilizzate e i loro "suoni di sistema" sarebbero solo ingombro.
            if principale or suoi:
                uscite.append((not principale, _riga_uscita(dispositivo, principale)))
                programmi += righe if principale else suoi
        except COMError:
            continue  # uscita scollegata mentre la si leggeva
    uscite.sort(key=lambda u: u[0])
    programmi.sort(key=lambda r: (r["nome"] == "Suoni di sistema", r["nome"].lower()))
    return [u for _, u in uscite] + programmi


@nel_thread_com
def imposta_volume(id_: str, livello: int) -> None:
    for volume in _regolabili.get(id_, []):
        if hasattr(volume, "SetMasterVolumeLevelScalar"):
            volume.SetMasterVolumeLevelScalar(livello / 100, None)
        else:
            volume.SetMasterVolume(livello / 100, None)


@nel_thread_com
def cambia_muto(id_: str) -> None:
    volumi = _regolabili.get(id_, [])
    if volumi:
        nuovo = not volumi[0].GetMute()
        for volume in volumi:
            volume.SetMute(nuovo, None)


@nel_thread_com
def audio_acceso() -> bool | None:
    uscita = _uscita_predefinita()
    return None if uscita is None else not _volume(uscita).GetMute()


@nel_thread_com
def accendi_audio(acceso: bool) -> None:
    _volume(_uscita_predefinita()).SetMute(not acceso, None)


@nel_thread_com
def regola_audio(passo: int) -> tuple[int, bool] | None:
    """Sposta il volume dell'uscita principale e dice livello e muto. Alzarlo toglie il muto."""
    uscita = _uscita_predefinita()
    if uscita is None:
        return None
    volume = _volume(uscita)
    livello = round(volume.GetMasterVolumeLevelScalar() * 100)
    if passo > 0:
        volume.SetMute(False, None)
    if passo:
        livello = max(0, min(livello + passo, 100))
        volume.SetMasterVolumeLevelScalar(livello / 100, None)
    return livello, bool(volume.GetMute())


@nel_thread_com
def microfono_acceso() -> bool | None:
    """Vero se almeno un microfono è aperto: "spento" deve voler dire tutti spenti."""
    muti = [_volume(m).GetMute() for m in _dispositivi(EDataFlow.eCapture)]
    return not all(muti) if muti else None


@nel_thread_com
def accendi_microfono(acceso: bool) -> None:
    for microfono in _dispositivi(EDataFlow.eCapture):
        _volume(microfono).SetMute(not acceso, None)
