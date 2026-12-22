# Fa partire la pulsantiera con Windows, nascosta (icona vicino all'orologio).
#   .\avvio_automatico.ps1           attiva e avvia subito
#   .\avvio_automatico.ps1 -Togli    disattiva
param([switch]$Togli)

$collegamento = Join-Path ([Environment]::GetFolderPath('Startup')) 'Pulsantiera S7.lnk'

if ($Togli) {
    if (Test-Path -LiteralPath $collegamento) { Remove-Item -LiteralPath $collegamento }
    'Avvio automatico disattivato.'
    return
}

$uvw = (Get-Command uvw -ErrorAction Stop).Source
$nuovo = (New-Object -ComObject WScript.Shell).CreateShortcut($collegamento)
$nuovo.TargetPath = $uvw
# --isolated: ambiente su C:, perche' da D: Windows riduce i privilegi del programma.
$nuovo.Arguments = 'run --isolated --frozen pythonw -m pulsantiera'
$nuovo.WorkingDirectory = $PSScriptRoot
$nuovo.Description = 'Pulsantiera S7'
$nuovo.Save()
Start-Process -FilePath $collegamento
"Avvio automatico attivo: $collegamento"
