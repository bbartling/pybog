<#
.SYNOPSIS
  Pull one explicitly named toolchain image.

.DESCRIPTION
  Refuses to pull latest unless -AllowMovingTag is set.
  Does not change Docker Desktop, WSL, or Niagara.
#>
param(
  [Parameter(Mandatory = $true)][string]$Image,
  [switch]$AllowMovingTag
)

$ErrorActionPreference = "Stop"
if ($Image -match ":latest$" -and -not $AllowMovingTag) {
  Write-Error "Refusing to pull latest. Pass a digest, or set -AllowMovingTag for a development pull."
  exit 2
}
& docker pull $Image
exit $LASTEXITCODE
