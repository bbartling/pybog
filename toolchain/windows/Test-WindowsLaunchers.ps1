<#
.SYNOPSIS
  Run the Windows launcher checks that do not need Docker Desktop or Niagara.

.DESCRIPTION
  Writes reports under the system temp directory. Exit 0 means the checks
  passed. This is not a Docker Desktop qualification and not a Niagara decode.
#>
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path (Join-Path $root "toolchain/windows/Invoke-PyBog.ps1"))) {
  $root = (Get-Location).Path
}
$work = Join-Path ([System.IO.Path]::GetTempPath()) ("pybog-launchers-" + [guid]::NewGuid().ToString("n"))
New-Item -ItemType Directory -Path $work | Out-Null
Push-Location $work
try {
  & (Join-Path $root "toolchain/windows/Test-PyBogEnvironment.ps1") -OutFile (Join-Path $work "pybog-environment.json")
  $code = $LASTEXITCODE
  if (-not (Test-Path (Join-Path $work "pybog-environment.json"))) {
    Write-Error "environment report was not written"
    exit 1
  }
  if ($code -ne 0 -and $code -ne 2) {
    Write-Error "environment report exited $code"
    exit 1
  }

  Remove-Item -LiteralPath (Join-Path $work "pybog-environment.json")
  & (Join-Path $root "toolchain/windows/Install-PyBog.ps1")
  $code = $LASTEXITCODE
  if ($code -ne 0 -and $code -ne 2) {
    Write-Error "unauthorized install exited $code"
    exit 1
  }
  if (Test-Path (Join-Path $work "pybog-environment.json")) { throw "Install wrote an environment report" }
  if (Test-Path (Join-Path $work "pybog-install-state.json")) {
    Write-Error "unauthorized install wrote pybog-install-state.json"
    exit 1
  }

  & (Join-Path $root "toolchain/windows/Test-PyBogPaths.ps1")
  if ($LASTEXITCODE -ne 0) {
    Write-Error "path checks failed"
    exit 1
  }

  $empty = Join-Path $work "pack-empty"
  New-Item -ItemType Directory -Path $empty | Out-Null
  & (Join-Path $root "toolchain/Test-PyBogNiagara.ps1") -NiagaraHome "C:\Niagara\missing" -TestPack $empty
  if ($LASTEXITCODE -eq 0) {
    Write-Error "missing manifest passed"
    exit 1
  }
  $report = Get-Content (Join-Path $empty "niagara-out\niagara-report.json") -Raw | ConvertFrom-Json
  if ($report.niagara_bogcheck -eq "PASS" -or $report.failure_kind -ne "manifest_mismatch") {
    Write-Error "missing manifest was not rejected"
    exit 1
  }

  $pack = Join-Path $work "pack"
  $bogs = Join-Path $pack "bogs"
  New-Item -ItemType Directory -Path $bogs | Out-Null
  $archive = Join-Path $bogs "Example.bog"
  Set-Content -LiteralPath $archive -Value "not-a-real-archive" -Encoding ascii
  $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash.ToLower()
  @{ archives = @(@{ file = "bogs/Example.bog"; sha256 = $hash }); niagara_bogcheck = "NOT RUN" } |
    ConvertTo-Json -Depth 4 |
    Set-Content (Join-Path $pack "manifest.json")
  & (Join-Path $root "toolchain/Test-PyBogNiagara.ps1") -NiagaraHome "C:\Niagara\missing" -TestPack $pack
  if ($LASTEXITCODE -ne 2) {
    Write-Error "missing Niagara did not stay NOT RUN"
    exit 1
  }
  $niagara = Get-Content (Join-Path $pack "niagara-out\niagara-report.json") -Raw | ConvertFrom-Json
  if ($niagara.niagara_bogcheck -ne "NOT RUN" -or $niagara.failure_kind -ne "missing_niagara" -or $niagara.niagara_runtime -ne "NOT RUN") {
    Write-Error "missing Niagara report was wrong"
    exit 1
  }

  Write-Output "Windows launcher checks passed. This is not a Docker Desktop run."
  exit 0
}
finally {
  Pop-Location
  Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}
