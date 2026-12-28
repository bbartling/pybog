# CDL toolchain image

The engineering toolchain is a Linux container. After the image is present, a model build does not download compilers or libraries.

```bash
docker build -f toolchain/Dockerfile -t pybog-toolchain:dev .
docker run --rm --network none pybog-toolchain:dev
```

The default command checks the lock, checks `PyBogExamples.ExhaustFanEnable` with OpenModelica, simulates the Buildings hysteresis validation model, validates the example as CDL, writes CXF, and writes a commissioning `.bog`. The report marks Niagara BogCheck and station runtime as `NOT RUN`.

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

```bash
docker pull ghcr.io/bbartling/pybog-toolchain:latest
docker run --rm --network none \
  -v "$PWD:/work" -w /work \
  ghcr.io/bbartling/pybog-toolchain:latest \
  pybog build MySequence.mo -o build
```

Windows PowerShell:

```powershell
docker pull ghcr.io/bbartling/pybog-toolchain:latest
docker run --rm --network none `
  -v "${PWD}:/work" -w /work `
  ghcr.io/bbartling/pybog-toolchain:latest `
  pybog build MySequence.mo -o build
```

After the build, the same image can write the Niagara test pack:

```bash
docker run --rm --network none \
  -v "$PWD:/work" -w /work \
  ghcr.io/bbartling/pybog-toolchain:latest \
  pybog generate-test-pack build/niagara/MySequence.bog -o test-pack
```

The published image name is `ghcr.io/bbartling/pybog-toolchain`.

Easy pull, which moves when a newer toolchain build passes:

```bash
docker pull ghcr.io/bbartling/pybog-toolchain:latest
docker run --rm --network none ghcr.io/bbartling/pybog-toolchain:latest
```

Pin a build by digest when the result must not change:

```bash
docker pull ghcr.io/bbartling/pybog-toolchain@sha256:<digest>
```

After `pip install pybog`, the same image is the container backend:

```bash
pybog doctor
pybog bootstrap
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ExhaustFanEnable.mo -o build
```

`pybog build` checks the Modelica source, validates CDL, writes CXF, and writes a commissioning archive only when those gates pass. Simulation runs only with `--simulate`, and a block with unbound inputs fails that stage. `--requirements` plus `--check-model` simulates a driver model and compares the trace with the requirement cases. A failed requirement writes no archive. Niagara BogCheck and station runtime stay `NOT RUN`.

```bash
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ExhaustFanEnable.mo \
  -o build \
  --requirements examples/cdl_bogs/making_cdl/requirements/exhaust_fan_enable.json \
  --check-model examples/cdl_bogs/making_cdl/PyBogExamples/ExhaustFanEnableCheck.mo
```
