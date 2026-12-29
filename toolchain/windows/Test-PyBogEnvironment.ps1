<#
.SYNOPSIS
  Report whether this Windows computer can run the PyBog toolchain.

.DESCRIPTION
  Does not install software, start Niagara, or change Docker or WSL.
  Writes pybog-environment.json in the current directory unless -OutFile is set.
#>
param(
  [string]$OutFile = "pybog-environment.json",
  [switch]$NoFile
)

$ErrorActionPreference = "Continue"

function Get-DocumentsPath {
  try {
    return [Environment]::GetFolderPath("MyDocuments")
  } catch {
    return $null
  }
}

function Convert-NativeText {
  param($Value)
  if ($null -eq $Value) { return $null }
  $text = ($Value | Out-String)
  return ($text -replace "`0", "").Trim()
}

$docker = Get-Command docker -ErrorAction SilentlyContinue
$dockerReady = $false
$linuxContainers = $false
$dockerVersion = $null
if ($docker) {
  $dockerVersion = (& docker version --format "{{.Server.Version}}" 2>$null)
  if ($LASTEXITCODE -eq 0 -and $dockerVersion) {
    $dockerReady = $true
    $osType = (& docker info --format "{{.OSType}}" 2>$null)
    $linuxContainers = ($osType -eq "linux")
  }
}

$wsl = $null
$wsl2 = $false
if (Get-Command wsl.exe -ErrorAction SilentlyContinue) {
  $wsl = Convert-NativeText (& wsl.exe --status 2>$null)
  $wslList = Convert-NativeText (& wsl.exe -l -v 2>$null)
  if ($wsl -match "Default Version:\s*2") { $wsl2 = $true }
  if ($wslList -match "\s2\s") { $wsl2 = $true }
}
$dockerDesktop = [bool](Get-Process -Name "Docker Desktop" -ErrorAction SilentlyContinue)
$pythonVersion = $null
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd) {
  $pythonVersion = (& python --version 2>&1 | Out-String).Trim()
}

$niagara = @()
foreach ($root in @("C:\Niagara", "C:\Program Files\Niagara", "C:\Program Files (x86)\Niagara")) {
  if (Test-Path $root) {
    $niagara += $root
  }
}

$documents = Get-DocumentsPath
$profileDocuments = $null
if ($env:USERPROFILE) { $profileDocuments = Join-Path $env:USERPROFILE "Documents" }
$redirected = $false
if ($documents -and ($documents -match "OneDrive")) { $redirected = $true }
if ($documents -and $profileDocuments -and ($documents.TrimEnd("\", "/") -ne $profileDocuments.TrimEnd("\", "/"))) {
  $redirected = $true
}
$freeGb = $null
try {
  $drive = Get-PSDrive -Name ($env:SystemDrive.Substring(0,1)) -ErrorAction Stop
  $freeGb = [math]::Round($drive.Free / 1GB, 1)
} catch {
  $freeGb = $null
}
$lockVersion = $null
$lockPath = Join-Path (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)) "lock.json"
if (Test-Path $lockPath) {
  $lockVersion = (Get-Content $lockPath -Raw | ConvertFrom-Json).toolchain_version
}

$report = [ordered]@{
  powershell = $PSVersionTable.PSVersion.ToString()
  windows = [Environment]::OSVersion.VersionString
  documents = $documents
  documents_profile = $profileDocuments
  documents_redirected = $redirected
  architecture = $env:PROCESSOR_ARCHITECTURE
  is_64bit = [Environment]::Is64BitOperatingSystem
  free_gb = $freeGb
  docker_command = [bool]$docker
  docker_desktop_running = $dockerDesktop
  docker_ready = $dockerReady
  docker_version = $dockerVersion
  linux_containers = $linuxContainers
  wsl_status = $wsl
  wsl2 = $wsl2
  niagara_install_roots = $niagara
  python = [bool]$pythonCmd
  python_version = $pythonVersion
  toolchain_version = $lockVersion
  toolchain_image = $env:PYBOG_TOOLCHAIN_IMAGE
  note = "This report does not install Docker, reset WSL, or start Niagara."
}

if (-not $NoFile) { $report | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 -LiteralPath $OutFile -ErrorAction Stop }
$report | ConvertTo-Json -Depth 4
if (-not $dockerReady -or -not $linuxContainers) { exit 2 }
exit 0
