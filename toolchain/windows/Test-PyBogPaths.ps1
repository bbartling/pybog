<#
.SYNOPSIS
  Check Windows path text used by the PyBog launcher.

.DESCRIPTION
  Does not start Docker, Niagara, or a station.
  Exercises the launcher mapping, including spaces, Unicode, and an external output.
#>
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$invoke = Get-Content -LiteralPath (Join-Path $here "Invoke-PyBog.ps1") -Raw
if ($invoke -notmatch "Convert-ToContainerPath") {
  Write-Error "Invoke-PyBog.ps1 does not map project paths"
  exit 1
}

$root = Join-Path ([System.IO.Path]::GetTempPath()) ("PyBog Projects " + [guid]::NewGuid().ToString("n"))
$project = Join-Path $root "冷却"
$models = Join-Path $project "models"
New-Item -ItemType Directory -Force -Path $models | Out-Null
$source = Join-Path $models "Fan Enable.mo"
Set-Content -LiteralPath $source -Value "block FanEnable end FanEnable;" -Encoding ascii
$external = Join-Path $root "external out"
New-Item -ItemType Directory -Force -Path $external | Out-Null

New-Item -ItemType Directory -Path (Join-Path $project "build") | Out-Null
$implicit = & (Join-Path $here "Invoke-PyBog.ps1") -Project $project -PlanOnly build $source
$implicitPlan = $implicit | ConvertFrom-Json
if ($implicitPlan.arguments[0] -ne "build" -or $implicitPlan.arguments[1] -ne "/work/models/Fan Enable.mo") {
  throw "Implicit output changed the command or source"
}
$plan = & (Join-Path $here "Invoke-PyBog.ps1") -Project $project -PlanOnly build $source -o (Join-Path $project "runs/fan")
$parsed = $plan | ConvertFrom-Json
$mappedSource = @($parsed.arguments) | Where-Object { $_ -like "/work/*" } | Select-Object -First 1
if ($mappedSource -ne "/work/models/Fan Enable.mo") {
  Write-Error "mapped source was $mappedSource"
  exit 1
}

$relativePlan = & (Join-Path $here "Invoke-PyBog.ps1") -Project $project -PlanOnly build "models\Fan Enable.mo" -o "runs/fan"
$relativeParsed = $relativePlan | ConvertFrom-Json
if (@($relativeParsed.arguments) -notcontains "/work/models/Fan Enable.mo") {
  Write-Error "backslash relative source was not mapped: $($relativeParsed.arguments -join ' ')"
  exit 1
}

$outsideSource = Join-Path $root "Outside Fan.mo"
Set-Content -LiteralPath $outsideSource -Value "block OutsideFan end OutsideFan;" -Encoding ascii
$outsideRejected = $false
try {
  & (Join-Path $here "Invoke-PyBog.ps1") -Project $project -PlanOnly build $outsideSource | Out-Null
  if ($LASTEXITCODE -ne 0) { $outsideRejected = $true }
} catch {
  $outsideRejected = $true
}
if (-not $outsideRejected) {
  Write-Error "source outside the project was accepted"
  exit 1
}
$mounts = @($parsed.mounts) -join " "
if ($mounts -notmatch ":/work:ro") {
  Write-Error "project mount was not read-only: $mounts"
  exit 1
}
if ($mounts -notmatch ":/work/runs:rw") {
  Write-Error "nested output mount was missing: $mounts"
  exit 1
}

$outside = & (Join-Path $here "Invoke-PyBog.ps1") -Project $project -PlanOnly build $source -o (Join-Path $external "fan")
$outsidePlan = $outside | ConvertFrom-Json
$outsideMounts = @($outsidePlan.mounts) -join " "
if ($outsideMounts -notmatch ":/work:ro") {
  Write-Error "external output left the project writable: $outsideMounts"
  exit 1
}
if ($outsideMounts -notmatch ":/pybog/out:rw") {
  Write-Error "external output mount was missing: $outsideMounts"
  exit 1
}

Remove-Item -LiteralPath $root -Recurse -Force
Write-Output "Windows path mapping checks passed. This is not a Docker Desktop run."
exit 0
