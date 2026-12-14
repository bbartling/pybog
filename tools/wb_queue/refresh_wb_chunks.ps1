# Refresh wb-chunks/ from wb-batch-* (12 bogs per folder).
# Prefer BOGS_FINAL env, else ~/Documents/bogs-final (never tools/wb_queue).
$ErrorActionPreference = 'Stop'
if ($env:BOGS_FINAL) {
  $root = $env:BOGS_FINAL
} else {
  $root = Join-Path $env:USERPROFILE 'Documents\bogs-final'
}
if (-not (Test-Path (Join-Path $root 'wb-batch-elementary'))) {
  throw "wb-batch-elementary not found under $root. Set BOGS_FINAL or rebuild the massive batch first."
}
$chunksRoot = Join-Path $root 'wb-chunks'
if (Test-Path $chunksRoot) { Remove-Item $chunksRoot -Recurse -Force }
New-Item -ItemType Directory -Path $chunksRoot | Out-Null
function Make-Chunks($srcDir, $prefix, $size) {
  $files = Get-ChildItem $srcDir -Filter *.bog | Sort-Object Name
  $n = 1
  for ($i = 0; $i -lt $files.Count; $i += $size) {
    $slice = $files[$i..([Math]::Min($i+$size-1, $files.Count-1))]
    $name = '{0}-{1:D2}' -f $prefix, $n
    $dest = Join-Path $chunksRoot $name
    New-Item -ItemType Directory -Path $dest | Out-Null
    foreach ($f in $slice) { Copy-Item $f.FullName (Join-Path $dest $f.Name) }
    Write-Host "$name : $($slice.Count) bogs"
    $n++
  }
}
Make-Chunks (Join-Path $root 'wb-batch-elementary') 'E' 12
Make-Chunks (Join-Path $root 'wb-batch-g36') 'G' 12
Make-Chunks (Join-Path $root 'wb-batch-composed') 'C' 12
Write-Host "total chunks: $((Get-ChildItem $chunksRoot -Directory).Count)  bogs: $((Get-ChildItem $chunksRoot -Recurse -Filter *.bog).Count)"
