<#
.SYNOPSIS
  Run a PyBog engineering command in the toolchain image.

.DESCRIPTION
  Mounts the project directory and runs pybog inside the selected image.
  Set PYBOG_TOOLCHAIN_IMAGE to a digest. This script does not pull latest
  and does not start Niagara.
#>
param(
  [Parameter(Mandatory = $true)][string]$Project,
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$PybogArgs
)

$ErrorActionPreference = "Stop"
$image = $env:PYBOG_TOOLCHAIN_IMAGE
if (-not $image) {
  Write-Error "Set PYBOG_TOOLCHAIN_IMAGE to ghcr.io/bbartling/pybog-toolchain@sha256:<digest>."
  exit 2
}
if (-not $PybogArgs -or $PybogArgs.Count -eq 0) {
  Write-Error "Pass the pybog arguments after the project directory."
  exit 2
}

$projectPath = (Resolve-Path $Project).Path
$dockerArgs = @(
  "run", "--rm", "--network", "none",
  "-e", "HOME=/tmp",
  "-e", "PYBOG_TOOLCHAIN_IMAGE=$image",
  "-v", "${projectPath}:/work",
  "-w", "/work",
  $image,
  "pybog"
) + $PybogArgs

& docker @dockerArgs
exit $LASTEXITCODE
