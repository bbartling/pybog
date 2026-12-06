<#
Build BogCheck against a local Niagara 4 install.

  powershell -File tools/bogcheck/build.ps1 -NiagaraHome C:\path\to\Niagara-4.15 [-OutDir $env:TEMP\bogcheck]

Uses the JDK that ships with the Niagara install (jre\bin\javac.exe) and
compiles against modules\baja.jar. jar.exe comes from that JDK or, if absent, from PATH. Writes launch.jar and bogcheck.jar to OutDir.
#>
param(
  [Parameter(Mandatory = $true)][string]$NiagaraHome,
  [string]$OutDir = (Join-Path $env:TEMP 'bogcheck')
)
$ErrorActionPreference = 'Stop'
$javac = Join-Path $NiagaraHome 'jre\bin\javac.exe'
$jar = Join-Path $NiagaraHome 'jre\bin\jar.exe'
if (-not (Test-Path $jar)) { $jar = (Get-Command jar.exe -ErrorAction SilentlyContinue).Source }
if (-not $jar) { throw 'jar.exe not found in the Niagara JDK or on PATH' }
$baja = Join-Path $NiagaraHome 'modules\baja.jar'
foreach ($p in @($javac, $jar, $baja)) { if (-not (Test-Path $p)) { throw "missing $p" } }
$src = Join-Path $PSScriptRoot 'src\bogcheck'
$cls = Join-Path $OutDir 'classes'
$lcls = Join-Path $OutDir 'launch-classes'
New-Item -ItemType Directory -Force -Path $cls, $lcls | Out-Null
& $javac -source 8 -target 8 -nowarn -cp $baja -d $lcls (Join-Path $src 'Launch.java')
if ($LASTEXITCODE) { throw 'javac Launch failed' }
& $javac -source 8 -target 8 -nowarn -cp $baja -d $cls (Join-Path $src 'BogCheck.java')
if ($LASTEXITCODE) { throw 'javac BogCheck failed' }
& $jar cf (Join-Path $OutDir 'launch.jar') -C $lcls bogcheck
& $jar cf (Join-Path $OutDir 'bogcheck.jar') -C $cls bogcheck
Write-Output "built $OutDir\launch.jar and $OutDir\bogcheck.jar"
