param(
    [Parameter(Mandatory)]
    [string]$Executable
)

$ErrorActionPreference = 'Stop'
$path = (Resolve-Path -LiteralPath $Executable).Path
$directory = Split-Path -Parent $path
$launcher = Start-Process -FilePath $path -WorkingDirectory $env:RUNNER_TEMP -PassThru
try {
    $editor = $null
    for ($attempt = 0; $attempt -lt 90 -and !$launcher.HasExited; $attempt++) {
        # PyInstaller's single-file launcher starts a second process for the Qt app.
        $editor = Get-Process -Name $launcher.ProcessName -ErrorAction SilentlyContinue |
            Where-Object { $_.Path -eq $path -and $_.MainWindowTitle -eq 'Mirada' } |
            Select-Object -First 1
        if ($editor) { break }
        Start-Sleep -Milliseconds 500
    }
    if ($launcher.HasExited) { throw "Mirada avsluttet under oppstart med kode $($launcher.ExitCode)." }
    if (!$editor) { throw 'Mirada åpnet ikke hovedvinduet.' }
    if (!$editor.CloseMainWindow() -or !$launcher.WaitForExit(30000)) { throw 'Mirada lukket ikke hovedvinduet.' }
    if ($launcher.ExitCode -ne 0) { throw "Mirada avsluttet med kode $($launcher.ExitCode)." }

    $script = Get-Content (Join-Path $directory 'data/mirada/guion.md') -Raw -Encoding UTF8
    if ($script -notlike '# Innledning*') { throw 'Det norske eksempelmanuset ble ikke lagret.' }
    if (!(Test-Path (Join-Path $directory 'data/mirada/config.json'))) { throw 'Portable innstillinger mangler.' }
} finally {
    if (!$launcher.HasExited) { $launcher.Kill($true) }
}
