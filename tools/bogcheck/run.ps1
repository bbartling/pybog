<#
Decode .bog files with BogCheck under the Niagara Runtime Environment (nre).

  powershell -File tools/bogcheck/run.ps1 -NiagaraHome C:\path\to\Niagara-4.15 -Target <file.bog|dir> [-OutDir $env:TEMP\bogcheck]

Run build.ps1 first. Writes bogcheck-out.txt / bogcheck-err.txt to OutDir and
prints the SUMMARY line.
Exits 0 when every archive decodes, 1 on any FAIL, 2 on timeout and 3 when
no SUMMARY line was written. Both streams are combined into bogcheck-log.txt,
which is the file to pass to `python -m validation.evidence ingest-bogcheck`. Each PASS/FAIL line is followed by the archive's
sha256 so evidence binds to one exact file. This decodes archives only; it
does not start a station or run any logic.
#>
param(
  [Parameter(Mandatory = $true)][string]$NiagaraHome,
  [Parameter(Mandatory = $true)][string]$Target,
  [string]$OutDir = (Join-Path $env:TEMP 'bogcheck'),
  [int]$TimeoutSec = 900
)
$ErrorActionPreference = 'Continue'
$nre = Join-Path $NiagaraHome 'bin\nre.exe'
$launchJar = Join-Path $OutDir 'launch.jar'
$bogcheckJar = Join-Path $OutDir 'bogcheck.jar'
foreach ($p in @($nre, $launchJar, $bogcheckJar)) { if (-not (Test-Path $p)) { throw "missing $p (run build.ps1?)" } }
$Target = (Resolve-Path $Target).Path
$policyFile = Join-Path $OutDir 'bogcheck.policy'
$u = { param($x) 'file:/' + ($x -replace '\\', '/') }
$targetGlob = (Join-Path $Target '-') -replace '\\', '\\'
@"
grant codeBase "$(& $u $launchJar)" { permission java.security.AllPermission; };
grant codeBase "$(& $u $bogcheckJar)" { permission java.security.AllPermission; };
grant { permission java.io.FilePermission "$targetGlob", "read"; permission java.io.FilePermission "$($Target -replace '\\', '\\')", "read"; };
"@ | Set-Content -Encoding ascii $policyFile
$stdin = Join-Path $OutDir 'empty-stdin.txt'
"`r`n" | Set-Content -Encoding ascii $stdin
$outLog = Join-Path $OutDir 'bogcheck-out.txt'
$errLog = Join-Path $OutDir 'bogcheck-err.txt'
$p = Start-Process -FilePath $nre -ArgumentList @(
  ('"' + "-@Xbootclasspath/a:$launchJar" + '"'),
  ('"' + "-@Djava.security.policy=$(& $u $policyFile)" + '"'),
  '-@Djava.awt.headless=true',
  'bogcheck.Launch', ('"' + $bogcheckJar + '"'), ('"' + $Target + '"')
) -RedirectStandardInput $stdin -RedirectStandardError $errLog -RedirectStandardOutput $outLog -PassThru -WindowStyle Hidden
$deadline = (Get-Date).AddSeconds($TimeoutSec)
$timedOut = $false
while (-not $p.HasExited) {
  if ((Get-Date) -gt $deadline) { Write-Output "TIMEOUT after ${TimeoutSec}s"; $timedOut = $true; break }
  if ((Test-Path $errLog) -and (Select-String -Path $errLog -Pattern 'BOGCHECK_DONE' -Quiet)) { break }
  Start-Sleep -Milliseconds 750
}
if (-not $p.HasExited) { $p.WaitForExit(5000) | Out-Null }
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
# BogCheck results may land on either stream; keep one combined log for ingest.
$log = Join-Path $OutDir 'bogcheck-log.txt'
Get-Content $outLog, $errLog -ErrorAction SilentlyContinue | Set-Content -Encoding utf8 $log
Select-String -Path $log -Pattern '^(RUNTIME|SUMMARY|FAIL)' | ForEach-Object { $_.Line }
Write-Output "log: $log"
# Exit status for automation: 0 = all archives decoded, 1 = at least one FAIL,
# 2 = timeout, 3 = no SUMMARY line (checker did not finish or crashed).
if ($timedOut) { exit 2 }
$summary = Select-String -Path $log -Pattern '^SUMMARY\s+files=(\d+)\s+passed=(\d+)\s+failed=(\d+)' | Select-Object -Last 1
if (-not $summary) { Write-Output 'no SUMMARY line in log'; exit 3 }
if ([int]$summary.Matches[0].Groups[3].Value -gt 0) { exit 1 }
exit 0
