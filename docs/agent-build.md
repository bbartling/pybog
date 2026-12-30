# From an HVAC request to a Niagara file

The technician supplies the sequence and reviews the result. Handle the tools locally. Explain a dependency only when it needs user action.

1. For a supplied test pack, follow its AGENTS.md instead. For a new build, confirm units, states, timing, initial conditions and missing requirements. Use a new project folder. Never connect to a station or equipment.
2. Check Windows prerequisites with `toolchain/windows/Install-PyBog.ps1` in diagnostic mode. Reuse working Docker Desktop and Linux containers. If absent, explain prerequisites, obtain consent and use `-AuthorizeInstall` only when appropriate. Respect IT policies and installer prompts. Recheck after restart. Do not reset WSL.
3. Read the maintainer-provided pybog-toolchain.json. Verify the expected repository, full revision, platform and lock hash against the matching checkout. If absent or inconsistent, stop and report the missing release information. Never guess a tag. Use the example below from the repository root. Change the run folder for every attempt.
4. For the supplied example use the files as written. For a custom sequence author the controller .mo, a separate driver with the correct instance and an independent JSON case file before running the build. Include transitions and boundary cases. Do not change expected values to silence a failed check. Use a single source package and exact column names. Avoid nested parameter overrides.
5. Inspect validation.json and provenance. For anything handed to a human, run `pybog build` with **`--delivery`**, which requires PASS on reference simulation and functional testing (plus the usual CDL and archive gates). Exploratory builds without `--delivery` stay available for iteration and are labeled **unverified** in the report. Require all requested checks and export to pass for the selected inputs. Return a direct local link to the new .bog first, then a short verification summary with source and report links. A decode and a station test are separate. Never call a file field-ready. If blocked, return the reason and diagnostics without a substitute archive.

```powershell
$ErrorActionPreference = 'Stop'
$m = Get-Content .\pybog-toolchain.json -Raw | ConvertFrom-Json
if ($m.image -ne 'ghcr.io/bbartling/pybog-toolchain' -or $m.image_digest -cnotmatch '^sha256:[a-f0-9]{64}$') { throw 'Invalid image' }
$env:PYBOG_TOOLCHAIN_IMAGE = "$($m.image)@$($m.image_digest)"
docker pull $env:PYBOG_TOOLCHAIN_IMAGE
if ($LASTEXITCODE) { throw 'Image pull failed' }
$revision = docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' $env:PYBOG_TOOLCHAIN_IMAGE
if ($LASTEXITCODE -or $revision -ne $m.revision) { throw 'Image revision mismatch' }
$base = 'examples/cdl_bogs/making_cdl'
$run = 'runs/' + [guid]::NewGuid().ToString('n')
$arguments = @('build', "$base/PyBogExamples/ZoneCoolingThermostat.mo",
  '--check-model', "$base/PyBogExamples/ZoneCoolingThermostatCheck.mo",
  '--requirements', "$base/requirements/zone_cooling_thermostat.json")
.\toolchain\windows\Invoke-PyBog.ps1 -Project $PWD.Path -PybogArgs $arguments -o $run
if ($LASTEXITCODE) { throw "Build stopped. Review $run/reports/validation.json" }
Get-ChildItem "$run/niagara" -Filter '*.bog'
```

Keep Modelica, simulation, CXF and generation in the container. Optional host Niagara validation follows [station-parse-check.md](station-parse-check.md) with explicit human consent.
