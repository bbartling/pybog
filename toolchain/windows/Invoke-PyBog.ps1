<#
.SYNOPSIS
  Run a PyBog engineering command in the toolchain image.

.DESCRIPTION
  Maps project paths to /work and runs pybog inside the selected image.
  Set PYBOG_TOOLCHAIN_IMAGE to a digest, or place pybog-toolchain.json beside the project.
  This script does not pull latest and does not start Niagara.
#>
param(
  [Parameter(Mandatory = $true)][string]$Project,
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$PybogArgs
)

$ErrorActionPreference = "Stop"

function Convert-ToContainerPath {
  param([string]$PathText, [string]$ProjectRoot)
  $normalized = $PathText.Trim().Replace("\", "/")
  $root = $ProjectRoot.TrimEnd("\", "/").Replace("\", "/")
  if ($normalized -eq "." -or $normalized -eq $root) { return "/work" }
  if ($normalized.StartsWith($root + "/", [System.StringComparison]::OrdinalIgnoreCase)) {
    $relative = $normalized.Substring($root.Length).TrimStart("/")
    if ($relative -eq "") { return "/work" }
    return "/work/" + $relative
  }
  if (-not [System.IO.Path]::IsPathRooted($PathText)) {
    $combined = Join-Path $ProjectRoot $PathText
    if ((Test-Path -LiteralPath $combined) -or $PathText -match "[\\/]") {
      return Convert-ToContainerPath -PathText $combined -ProjectRoot $ProjectRoot
    }
  }
  return $PathText
}

$image = $env:PYBOG_TOOLCHAIN_IMAGE
if (-not $image) {
  $manifestPath = Join-Path (Get-Location) "pybog-toolchain.json"
  if (-not (Test-Path -LiteralPath $manifestPath)) {
    $manifestPath = Join-Path $Project "pybog-toolchain.json"
  }
  if (Test-Path -LiteralPath $manifestPath) {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($manifest.image -and $manifest.image_digest) {
      $image = "$($manifest.image)@$($manifest.image_digest)"
    }
  }
}
if (-not $image) {
  Write-Error "Set PYBOG_TOOLCHAIN_IMAGE or place pybog-toolchain.json with image and image_digest. This launcher does not pull latest."
  exit 2
}
if ($image -match ":latest$") {
  Write-Error "Refusing image tag latest. Use a digest or pybog-toolchain:dev."
  exit 2
}
if (-not $PybogArgs -or $PybogArgs.Count -eq 0) {
  Write-Error "Pass the pybog arguments after the project directory."
  exit 2
}

$projectPath = (Resolve-Path -LiteralPath $Project).Path
$mapped = @()
foreach ($arg in $PybogArgs) {
  $mapped += Convert-ToContainerPath -PathText $arg -ProjectRoot $projectPath
}

$outputIndex = [array]::IndexOf($PybogArgs, "-o")
if ($outputIndex -lt 0) { $outputIndex = [array]::IndexOf($PybogArgs, "--output") }
$mountMode = "rw"
$extraMounts = @()
if ($outputIndex -ge 0 -and $outputIndex + 1 -lt $PybogArgs.Count) {
  $outputArg = $PybogArgs[$outputIndex + 1]
  $outputFull = $outputArg
  if (-not [System.IO.Path]::IsPathRooted($outputArg)) {
    $outputFull = Join-Path $projectPath $outputArg
  }
  $outputParent = Split-Path -Parent $outputFull
  if (-not (Test-Path -LiteralPath $outputParent)) {
    New-Item -ItemType Directory -Force -Path $outputParent | Out-Null
  }
  $projectPrefix = $projectPath.TrimEnd("\", "/") + [System.IO.Path]::DirectorySeparatorChar
  $inside = $outputFull.StartsWith($projectPrefix, [System.StringComparison]::OrdinalIgnoreCase) -or ($outputFull -eq $projectPath)
  if (-not $inside) {
    $mountMode = "ro"
    $parentFull = (Resolve-Path -LiteralPath $outputParent).Path
    $extraMounts = @("-v", "${parentFull}:/pybog/out:rw")
    $mapped[$outputIndex + 1] = "/pybog/out/" + (Split-Path -Leaf $outputFull)
  }
}

$dockerArgs = @(
  "run", "--rm", "--network", "none",
  "-e", "HOME=/tmp",
  "-e", "PYBOG_TOOLCHAIN_IMAGE=$image",
  "-v", "${projectPath}:/work:${mountMode}"
) + $extraMounts + @(
  "-w", "/work",
  $image,
  "pybog"
) + $mapped

& docker @dockerArgs
exit $LASTEXITCODE
