<#
.SYNOPSIS
  Decode a PyBog test pack with BogCheck on a licensed Niagara install.

.DESCRIPTION
  Does not start a station and does not connect to a building network.
  If Niagara is missing, the report records NOT RUN rather than a pass.
  PASS requires every listed archive to match its digest and to decode.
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

$reportPath = Join-Path $OutDir "niagara-report.json"
if (Test-Path -LiteralPath $reportPath) { Remove-Item -Force -LiteralPath $reportPath }
$report = [ordered]@{
  test_pack = $TestPack
  niagara_home = $NiagaraHome
  niagara_bogcheck = "NOT RUN"
  niagara_runtime = "NOT RUN"
  failure_kind = $null
  runtime = $null
  archives = @()
}

function Write-Report {
  $report | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 $reportPath
}

try {
  $manifestPath = Join-Path $TestPack "manifest.json"
  if (-not (Test-Path -LiteralPath $manifestPath)) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "manifest_mismatch"
    $report.reason = "manifest.json is missing"
    Write-Report
    exit 1
  }
  $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
  if (-not $manifest.archives -or $manifest.archives.Count -eq 0) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "manifest_mismatch"
    $report.reason = "manifest lists no archives"
    Write-Report
    exit 1
  }

  $listed = @{}
  foreach ($item in $manifest.archives) {
    $file = Join-Path $TestPack $item.file
    if (-not (Test-Path -LiteralPath $file)) {
      $report.niagara_bogcheck = "FAIL"
      $report.failure_kind = "manifest_mismatch"
      $report.reason = "missing $($item.file)"
      Write-Report
      exit 1
    }
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLower()
    $matches = ($hash -eq $item.sha256)
    $report.archives += [ordered]@{
      file = $item.file
      expected_sha256 = $item.sha256
      actual_sha256 = $hash
      hash_matches = $matches
    }
    if (-not $matches) {
      $report.niagara_bogcheck = "FAIL"
      $report.failure_kind = "manifest_mismatch"
    $report.reason = "digest mismatch for $($item.file)"
      Write-Report
      exit 1
    }
    $leaf = Split-Path $file -Leaf
    if ($listed.ContainsKey($leaf) -or $item.file -ne "bogs/$leaf") { throw "Invalid archive entry" }
    $listed[$leaf] = $true
  }

  $bogDir = Join-Path $TestPack "bogs"
  $unexpected = @(Get-ChildItem -Path $bogDir -Filter *.bog | Where-Object { -not $listed.ContainsKey($_.Name) })
  if ($unexpected.Count -gt 0) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "manifest_mismatch"
    $report.reason = "unexpected archive $($unexpected[0].Name)"
    Write-Report
    exit 1
  }

  $nre = $null
  $nrePresent = $false
  try {
    $nre = Join-Path $NiagaraHome "bin\nre.exe"
    $nrePresent = [bool](Test-Path -LiteralPath $nre)
  } catch {
    $nrePresent = $false
  }
  if (-not $nrePresent) {
    $report.niagara_bogcheck = "NOT RUN"
    $report.failure_kind = "missing_niagara"
    $report.reason = "Niagara runtime not found at $NiagaraHome"
    Write-Report
    exit 2
  }
  $buildScript = Join-Path $TestPack "bogcheck\build.ps1"
  if (-not (Test-Path -LiteralPath $buildScript)) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "missing_dependencies"
    $report.reason = "BogCheck build.ps1 is missing"
    Write-Report
    exit 1
  }

  $bogcheck = Join-Path $TestPack "bogcheck"
  foreach ($stale in @("bogcheck-log.txt", "bogcheck-summary.txt")) {
    $stalePath = Join-Path $OutDir $stale
    if (Test-Path -LiteralPath $stalePath) { Remove-Item -Force -LiteralPath $stalePath }
  }
  & (Join-Path $bogcheck "build.ps1") -NiagaraHome $NiagaraHome -OutDir $OutDir
  if ($LASTEXITCODE -ne 0) {
    $report.niagara_bogcheck = "FAIL"
    $report.reason = "BogCheck build failed"
    Write-Report
    exit 1
  }

  $staleLog = Join-Path $OutDir "bogcheck-log.txt"
  if (Test-Path $staleLog) { Remove-Item -Force $staleLog }
  & (Join-Path $bogcheck "run.ps1") -NiagaraHome $NiagaraHome -Target $bogDir -OutDir $OutDir
  $runCode = $LASTEXITCODE
  $log = Join-Path $OutDir "bogcheck-log.txt"
  $report.log = $log
  if ($runCode -eq 2) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "timeout"
    $report.reason = "BogCheck timed out"
    Write-Report
    exit 1
  }
  if ($runCode -ne 0 -or -not (Test-Path $log)) {
    $report.niagara_bogcheck = "FAIL"
    $report.failure_kind = "decode_failure"
    $report.reason = "BogCheck did not decode every archive"
    Write-Report
    exit 1
  }
  $runtime = Select-String -Path $log -Pattern "^RUNTIME\s+" | Select-Object -Last 1
  if ($runtime) { $report.runtime = $runtime.Line }
  $summary = Select-String -Path $log -Pattern "SUMMARY\s+files=(\d+)\s+passed=(\d+)\s+failed=(\d+)" | Select-Object -Last 1
  if (-not $summary) {
    $report.niagara_bogcheck = "FAIL"
    $report.reason = "BogCheck wrote no SUMMARY"
    Write-Report
    exit 1
  }
  $files = [int]$summary.Matches[0].Groups[1].Value
  $passed = [int]$summary.Matches[0].Groups[2].Value
  $failed = [int]$summary.Matches[0].Groups[3].Value
  if ($files -ne $manifest.archives.Count -or $passed -ne $files -or $failed -ne 0) {
    $report.niagara_bogcheck = "FAIL"
    $report.reason = "BogCheck summary does not match the manifest"
    Write-Report
    exit 1
  }
  $logText = Get-Content $log -Raw
  $decoded = @{}
  foreach ($entry in [regex]::Matches($logText, '(?m)^PASS[ \t]+([^\r\n]+)\r?\n[ \t]+sha256=([a-fA-F0-9]{64})[ \t]*\r?$')) {
    $leaf = Split-Path $entry.Groups[1].Value.Trim() -Leaf
    if ($decoded.ContainsKey($leaf)) { throw "Repeated decoder result" }
    $decoded[$leaf] = $entry.Groups[2].Value
  }
  if ($decoded.Count -ne $files) { throw "Incomplete decode records" }
  foreach ($item in $manifest.archives) {
    if ($decoded[(Split-Path $item.file -Leaf)] -ne $item.sha256) {
      $report.niagara_bogcheck = "FAIL"
      $report.reason = "BogCheck log has no digest for $($item.file)"
      Write-Report
      exit 1
    }
  }
  $report.niagara_bogcheck = "PASS"
  $report.failure_kind = $null
  Write-Report
  exit 0
}
catch {
  $report.niagara_bogcheck = "FAIL"
  $report.reason = $_.Exception.Message
  Write-Report
  exit 1
}
