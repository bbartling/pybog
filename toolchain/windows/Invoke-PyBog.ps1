<#
.SYNOPSIS
  Run a PyBog engineering command in the toolchain image.

.DESCRIPTION
  Maps project paths to /work and runs pybog inside the selected image.
  Set PYBOG_TOOLCHAIN_IMAGE to a digest, or place pybog-toolchain.json beside the project.
  The project directory is mounted read-only. Only the output parent is writable.
  This script does not pull latest and does not start Niagara.
  -PlanOnly prints the mounts and mapped arguments and does not start Docker.
#>
[CmdletBinding(PositionalBinding = $false)]
param(
  [Parameter(Mandatory = $true, Position = 0)][string]$Project,
  [switch]$PlanOnly,
  # PowerShell treats -o as ambiguous with the common parameters -OutVariable and -OutBuffer.
  [Alias("Output")]
  [string]$o,
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$PybogArgs
)

$ErrorActionPreference = "Stop"

function Convert-ToContainerPath {
  param([string]$PathText, [string]$ProjectRoot)
  $normalized = $PathText.Trim().Replace("\", "/")
  if ([System.IO.Path]::IsPathRooted($PathText)) {
    $normalized = [System.IO.Path]::GetFullPath($PathText).Replace("\", "/")
  }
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

function Test-LooksLikePath {
  param([string]$Text)
  if ([string]::IsNullOrWhiteSpace($Text)) { return $false }
  if ($Text.StartsWith("-")) { return $false }
  if ([System.IO.Path]::IsPathRooted($Text)) { return $true }
  if ($Text -match "[\\/]") { return $true }
  return $false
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
if (-not $PlanOnly) {
  if (-not $image) {
    Write-Error "Set PYBOG_TOOLCHAIN_IMAGE or place pybog-toolchain.json with image and image_digest. This launcher does not pull latest."
    exit 2
  }
  if ($image -cne "pybog-toolchain:dev" -and $image -cnotmatch "^[^@ ]+@sha256:[a-f0-9]{64}$") {
    Write-Error "Refusing image tag latest. Use a digest or pybog-toolchain:dev."
    exit 2
  }
}
if ($PSBoundParameters.ContainsKey("o")) {
  $PybogArgs = @($PybogArgs) + @("-o", $o)
}
if (-not $PybogArgs -or $PybogArgs.Count -eq 0) {
  Write-Error "Pass the pybog arguments after the project directory."
  exit 2
}

$projectPath = (Resolve-Path -LiteralPath $Project).Path
$outputIndex = [array]::IndexOf($PybogArgs, "-o")
if ($outputIndex -lt 0) { $outputIndex = [array]::IndexOf($PybogArgs, "--output") }
$mapped = @()
for ($i = 0; $i -lt $PybogArgs.Count; $i++) {
  $arg = $PybogArgs[$i]
  if ($i -eq 0 -or $arg.StartsWith("-") -or $PybogArgs[$i - 1] -in @("--param","--class","--backend","--intervals","--stop-time")) {
    $mapped += $arg
    continue
  }
  $mappedArg = Convert-ToContainerPath -PathText $arg -ProjectRoot $projectPath
  $isOutput = ($outputIndex -ge 0 -and $i -eq ($outputIndex + 1))
  # An output directory may sit outside the project and is remapped below.
  # Any other path must land under /work. A leading slash is not enough:
  # Windows paths do not start with a slash, and a Linux path outside the
  # project does.
  if (-not $isOutput -and (Test-LooksLikePath $arg) -and -not $mappedArg.StartsWith("/work/")) {
    Write-Error "Path $arg is outside the project directory $projectPath."
    exit 2
  }
  $mapped += $mappedArg
}
if ($outputIndex -lt 0 -and $PybogArgs[0] -in @("build","generate-test-pack")) {
  $defaultOutput = if ($PybogArgs[0] -eq "build") { "runs/build" } else { "packs/test-pack" }
  $outputIndex = $PybogArgs.Count
  $PybogArgs = @($PybogArgs) + @("-o", $defaultOutput)
  $mapped += @("-o", $defaultOutput)
}
$mountMode = "ro"
$extraMounts = @()
$extraVolumes = @()
if ($outputIndex -ge 0 -and $outputIndex + 1 -lt $PybogArgs.Count) {
  $outputArg = $PybogArgs[$outputIndex + 1]
  $outputFull = $outputArg
  if (-not [System.IO.Path]::IsPathRooted($outputArg)) {
    $outputFull = Join-Path $projectPath $outputArg
  }
  $outputFull = [System.IO.Path]::GetFullPath($outputFull)
  $outputParent = Split-Path -Parent $outputFull
  if (-not $outputParent) { $outputParent = $projectPath }
  if (-not (Test-Path -LiteralPath $outputParent)) {
    New-Item -ItemType Directory -Force -Path $outputParent | Out-Null
  }
  $projectPrefix = $projectPath.TrimEnd("\", "/") + [System.IO.Path]::DirectorySeparatorChar
  $parentFull = (Resolve-Path -LiteralPath $outputParent).Path
  $inside = $outputFull.StartsWith($projectPrefix, [System.StringComparison]::OrdinalIgnoreCase) -or $outputFull.Equals($projectPath, [System.StringComparison]::OrdinalIgnoreCase)
  $writePrefix = $parentFull.TrimEnd("\", "/") + [System.IO.Path]::DirectorySeparatorChar
  if ($projectPath.StartsWith($writePrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Output parent contains the project."
  }
  if (-not $inside) {
    $extraVolumes = @("${parentFull}:/pybog/out:rw")
    $extraMounts = @("-v", $extraVolumes[0])
    $mapped[$outputIndex + 1] = "/pybog/out/" + (Split-Path -Leaf $outputFull)
  } elseif ($parentFull -eq $projectPath) {
    throw "Use a dedicated output parent such as runs/build."
  } else {
    $relativeParent = $parentFull.Substring($projectPath.Length).TrimStart("\", "/").Replace("\", "/")
    $extraVolumes = @("${parentFull}:/work/${relativeParent}:rw")
    $extraMounts = @("-v", $extraVolumes[0])
    $mapped[$outputIndex + 1] = "/work/" + $relativeParent + "/" + (Split-Path -Leaf $outputFull)
  }
}

$dockerArgs = @(
  "run", "--rm", "--network", "none",
  "-e", "HOME=/tmp",
  "-e", "PYBOG_TOOLCHAIN_IMAGE=$image",
  "-e", "PYBOG_TOOLCHAIN_DIGEST=$(if ($image -match '@(sha256:[a-f0-9]{64})$') { $Matches[1] })",
  "-v", "${projectPath}:/work:${mountMode}"
) + $extraMounts + @(
  "-w", "/work",
  $image,
  "pybog"
) + $mapped

if ($PlanOnly) {
  [ordered]@{
    image = $image
    mounts = @("${projectPath}:/work:${mountMode}") + $extraVolumes
    arguments = $mapped
    docker = $dockerArgs
  } | ConvertTo-Json -Depth 4
  exit 0
}

& docker @dockerArgs
exit $LASTEXITCODE
