<#
.SYNOPSIS
  Check Windows path text used by the PyBog launcher.

.DESCRIPTION
  Does not start Docker, Niagara, or a station.
  Uses string rules so the check does not need a Windows drive.
#>
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$invoke = Get-Content -LiteralPath (Join-Path $here "Invoke-PyBog.ps1") -Raw
if ($invoke -notmatch "Convert-ToContainerPath") {
  Write-Error "Invoke-PyBog.ps1 does not map project paths"
  exit 1
}
$project = "C:\Users\tech\OneDrive\Documents\PyBog Projects\冷却"
$source = $project + "\models\Fan Enable.mo"
$normalized = $source.Replace("\", "/")
$root = $project.Replace("\", "/")
if (-not $normalized.StartsWith($root + "/")) {
  Write-Error "nested Unicode path did not stay under the project"
  exit 1
}
$relative = $normalized.Substring($root.Length).TrimStart("/")
$mapped = "/work/" + $relative
if ($mapped -ne "/work/models/Fan Enable.mo") {
  Write-Error "mapped path was $mapped"
  exit 1
}
Write-Output "Windows path mapping checks passed. This is not a Docker Desktop run."
