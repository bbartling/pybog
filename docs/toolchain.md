# CDL toolchain image

The engineering toolchain is a Linux container. After the image is present, a model build does not download compilers or libraries.

```bash
docker build -f toolchain/Dockerfile -t pybog-toolchain:dev .
docker run --rm --network none pybog-toolchain:dev
```

The default command checks the lock, checks `PyBogExamples.ZoneCoolingThermostat` with OpenModelica, simulates the Buildings hysteresis validation model, validates the example as CDL, writes CXF, and writes a commissioning `.bog`. The report marks Niagara BogCheck and station runtime as `NOT RUN`.

Pins are in [`toolchain/lock.json`](../toolchain/lock.json).

| Profile | `PYBOG_PROFILE` | Buildings | Modelica Standard Library | OpenModelica |
| --- | --- | --- | --- | --- |
| Default continuity | `buildings14` | 14.0.0 | 4.1.0 | 1.26.3 |
| Standard 231 reference | `standard231` | 12.1.0 | 4.0.0 | 1.26.3 |

Buildings 12.1.0 is the library release ASHRAE Standard 231 references. It is not the default PyBog profile. The 12.1.0 release notes list OpenModelica 1.24.0; this image uses 1.26.3 for both profiles and records that difference.

```bash
docker run --rm --network none -e PYBOG_PROFILE=standard231 pybog-toolchain:dev
docker run --rm --network none pybog-toolchain:dev python3 /opt/pybog/verify.py
```

Windows PowerShell, with the project directory as the current directory:

```powershell
docker build -f toolchain/Dockerfile -t pybog-toolchain:dev .
docker run --rm --network none pybog-toolchain:dev
```

The image runs as user `pybog` (uid 10001). It contains no Niagara runtime, license, or Workbench files. A passing smoke test means the open-source tools ran. It does not mean a station ran the logic.

The container is the last step. Write or generate the Modelica source first. Then pull the image and run the build inside it. The container already contains OpenModelica, the libraries, modelica-json, and PyBog.

All branch builds, including `develop`, publish only `ghcr.io/bbartling/pybog-toolchain:sha-<commit>`. No moving tags are updated. Engineering runs should use a digest.

```bash
docker pull ghcr.io/bbartling/pybog-toolchain@sha256:<digest>
mkdir -p runs
docker run --rm --network none \
  -v "$PWD:/work:ro" -v "$PWD/runs:/work/runs:rw" -w /work \
  ghcr.io/bbartling/pybog-toolchain@sha256:<digest> \
  pybog build MySequence.mo -o runs/build
```

Windows PowerShell, from the project directory:

```powershell
$env:PYBOG_TOOLCHAIN_IMAGE = "ghcr.io/bbartling/pybog-toolchain@sha256:<digest>"
docker pull $env:PYBOG_TOOLCHAIN_IMAGE
powershell -File toolchain\windows\Test-PyBogEnvironment.ps1
powershell -File toolchain\windows\Invoke-PyBog.ps1 -Project . build MySequence.mo -o runs/build
```

`Install-PyBog.ps1` does not install Docker unless `-AuthorizeInstall` is set. It never resets WSL or installs Niagara.

After the build, the same image can write the Niagara test pack:

```bash
mkdir -p runs
docker run --rm --network none \
  -v "$PWD:/work:ro" -v "$PWD/runs:/work/runs:rw" -w /work \
  ghcr.io/bbartling/pybog-toolchain@sha256:<digest> \
  pybog generate-test-pack runs/build/niagara/MySequence.bog -o runs/test-pack
```

The published wheel and `pybog-toolchain.json` share a pinned GHCR digest. Run `pybog bootstrap` with Docker running to pull it. Set `PYBOG_TOOLCHAIN_IMAGE=pybog-toolchain:dev` only to test a local build.

```bash
pybog bootstrap
pybog doctor
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostat.mo -o runs/build
```

The Windows launcher mounts the project read-only and mounts only the output parent writable. PowerShell treats `-o` as ambiguous, so the launcher accepts `-o` and `--output`.

`pybog build` checks the Modelica source, compiles it with `translateModel`, validates CDL, writes CXF, and writes a commissioning archive only when those gates pass. `checkModel` is not compilation. The same parameter set is applied to the check, the compilation, the requirement simulation, and the export. Simulation runs only with `--simulate` or `--requirements`. A block with unbound inputs fails a bare `--simulate` stage. `--requirements` plus `--check-model` simulates a driver model and compares the trace with the requirement cases, including the recorded input values. A failed requirement writes diagnostics and no archive. Niagara BogCheck and station runtime stay `NOT RUN`.

```bash
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostat.mo \
  -o runs/build \
  --requirements examples/cdl_bogs/making_cdl/requirements/zone_cooling_thermostat.json \
  --check-model examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostatCheck.mo
```
