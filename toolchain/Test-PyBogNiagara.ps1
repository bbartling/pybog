<#
.SYNOPSIS
  Decode a PyBog test pack with BogCheck on a licensed Niagara install.

.DESCRIPTION
  Does not start a station and does not connect to a building network.
  If Niagara is missing, the report records NOT RUN rather than a pass.
#>
param(
  [Parameter(Mandatory = $true)][string]$NiagaraHome,
  [Parameter(Mandatory = $true)][string]$TestPack,
  [string]$OutDir = ""
)

$ErrorActionPreference = "Stop"
$TestPack = (Resolve-Path $TestPack).Path
if (-not $OutDir) { $OutDir = Join-Path $TestPack "niagara-out" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$manifestPath = Join-Path $TestPack "manifest.json"
$report = [ordered]@{
  test_pack = $TestPack
  niagara_home = $NiagaraHome
  niagara_bogcheck = "NOT RUN"
  niagara_runtime = "NOT RUN"
  archives = @()
}

function Write-Report {
  $report | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 (Join-Path $OutDir "niagara-report.json")
}

$nre = Join-Path $NiagaraHome "bin\nre.exe"
if (-not (Test-Path $nre)) {
  $report.niagara_bogcheck = "NOT RUN"
  $report.reason = "Niagara runtime not found at $nre"
  Write-Report
  Write-Error "Niagara runtime not found. BogCheck was not run."
  exit 2
}

$bogcheck = Join-Path $TestPack "bogcheck"
& (Join-Path $bogcheck "build.ps1") -NiagaraHome $NiagaraHome -OutDir $OutDir
if ($LASTEXITCODE -ne 0) {
  $report.niagara_bogcheck = "FAIL"
  $report.reason = "BogCheck build failed"
  Write-Report
  exit 1
}

$target = Join-Path $TestPack "bogs"
& (Join-Path $bogcheck "run.ps1") -NiagaraHome $NiagaraHome -Target $target -OutDir $OutDir
$runCode = $LASTEXITCODE
$log = Join-Path $OutDir "bogcheck-log.txt"
$report.niagara_bogcheck = if ($runCode -eq 0) { "PASS" } else { "FAIL" }
$report.log = $log
if (Test-Path $manifestPath) {
  $manifest = Get-Content $manifestPath -Raw | ConvertFrom-Json
  foreach ($item in $manifest.archives) {
    $file = Join-Path $TestPack $item.file
    $hash = (Get-FileHash -Algorithm SHA256 $file).Hash.ToLower()
    $report.archives += [ordered]@{
      file = $item.file
      expected_sha256 = $item.sha256
      actual_sha256 = $hash
      hash_matches = ($hash -eq $item.sha256)
    }
  }
}
Write-Report
exit $runCode
