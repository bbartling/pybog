<#
.SYNOPSIS
  Check the PyBog Windows prerequisites. Install nothing unless authorized.

.DESCRIPTION
  Never resets WSL, deletes Docker volumes, uninstalls software, or installs Niagara.
  Docker Desktop installation runs only when -AuthorizeInstall is set and Docker is missing.
#>
param(
  [switch]$AuthorizeInstall
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $here "Test-PyBogEnvironment.ps1") -NoFile
$ready = ($LASTEXITCODE -eq 0)

if ($ready) {
  Write-Output "Docker is ready for Linux containers. No installation was changed."
  exit 0
}

$statePath = Join-Path (Get-Location) "pybog-install-state.json"
if (Test-Path -LiteralPath $statePath) {
  Write-Output "A previous install attempt was recorded in pybog-install-state.json. Rechecking before any change."
}

if (-not $AuthorizeInstall) {
  Write-Output "Docker is not ready. Re-run with -AuthorizeInstall only after IT approval."
  Write-Output "Official installer: https://docs.docker.com/desktop/setup/install/windows-install/"
  exit 2
}

if ((Get-Command docker -ErrorAction SilentlyContinue) -or
    (Test-Path -LiteralPath "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe") -or
    (Test-Path -LiteralPath "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe")) {
  Write-Output "Docker is installed. Start Docker Desktop and select Linux containers, then retry."
  exit 2
}

$winget = Get-Command winget -ErrorAction SilentlyContinue
if (-not $winget) {
  Write-Output "winget is not available. Ask IT to install Docker Desktop from the official installer."
  exit 2
}

@{ authorized = $true; started = (Get-Date).ToString("o") } | ConvertTo-Json | Set-Content -Encoding utf8 $statePath
Write-Output "Installing Docker Desktop with winget. Accept the Docker agreement if prompted."
& winget install --id Docker.DockerDesktop --exact
if ($LASTEXITCODE -ne 0) {
  Write-Output "Docker Desktop installation did not finish. A restart or IT approval may be required."
  exit 2
}
Write-Output "Docker Desktop install command finished. Restart if Windows asks, then run Test-PyBogEnvironment.ps1 again."
exit 0
