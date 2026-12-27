#!/bin/sh
# Fa partire la pulsantiera con il Mac, nascosta (icona nella barra dei menu).
#   ./avvio_automatico.sh           attiva e avvia subito
#   ./avvio_automatico.sh --togli   disattiva
set -eu

nome=it.pulsantiera
agente="$HOME/Library/LaunchAgents/$nome.plist"
utente="gui/$(id -u)"

launchctl bootout "$utente/$nome" 2>/dev/null || true
if [ "${1:-}" = "--togli" ]; then
    rm -f "$agente"
    echo "Avvio automatico disattivato."
    exit
fi

cd "$(dirname "$0")"
uv sync --frozen --no-dev
mkdir -p "$(dirname "$agente")"
rm -f "$agente"
# Si avvia Python e non uv, così i permessi dati in Impostazioni di Sistema restano validi.
plutil -create xml1 "$agente"
metti() { plutil -insert "$@" "$agente"; }
metti Label -string "$nome"
metti ProgramArguments -array
for parte in "$PWD/.venv/bin/python" -m pulsantiera; do
    metti ProgramArguments -string "$parte" -append
done
metti WorkingDirectory -string "$PWD"
metti EnvironmentVariables -dictionary
metti EnvironmentVariables.PATH -string "$PATH"
metti EnvironmentVariables.PYTHONUNBUFFERED -string 1
metti RunAtLoad -bool true
metti ProcessType -string Interactive
metti StandardOutPath -string "$PWD/registro.log"
metti StandardErrorPath -string "$PWD/registro.log"

# launchd impiega un attimo a chiudere quella di prima.
for _ in 1 2 3 4 5; do
    if launchctl bootstrap "$utente" "$agente" 2>/dev/null; then
        echo "Avvio automatico attivo: $agente"
        exit
    fi
    sleep 1
done
echo "macOS non ha avviato la pulsantiera: guarda registro.log" >&2
exit 1
