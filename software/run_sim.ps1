# Cocktail Machine simulator on Windows (PowerShell; no hardware needed).
#   .\run_sim.ps1                   simulated Octopus
#   .\run_sim.ps1 -Octopus COM5     hybrid: REAL Octopus over USB, everything else simulated
#   .\run_sim.ps1 -Speed 10         simulate 10x faster
#   .\run_sim.ps1 -NoBrowser        don't open the admin page automatically
# If PowerShell refuses to run scripts:  powershell -ExecutionPolicy Bypass -File .\run_sim.ps1
param(
    [string]$Octopus = "",
    [double]$Speed = 1,
    [switch]$NoBrowser,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest
)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Creating virtual environment .venv ..."
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { & py -3 -m venv .venv }
    else {
        $python = Get-Command python -ErrorAction SilentlyContinue
        if (-not $python) { throw "Python 3 was not found. Install Python 3.10+ from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')." }
        & python -m venv .venv
    }
}
$stamp = Join-Path $PSScriptRoot ".venv\.deps-ok"
if (-not (Test-Path $stamp)) {
    Write-Host "Installing requirements (first run only) ..."
    & $venvPy -m pip install --disable-pip-version-check -q -r requirements-dev.txt
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
    Set-Content -Path $stamp -Value "ok"
}

$args2 = @("-m", "cocktail", "--sim", "--speed", "$Speed")
if ($Octopus) { $args2 += @("--octopus", $Octopus) }
if (-not $NoBrowser) { $env:COCKTAIL_OPEN_BROWSER = "1" } else { $env:COCKTAIL_OPEN_BROWSER = "0" }
if ($Rest) { $args2 += $Rest }
& $venvPy @args2
