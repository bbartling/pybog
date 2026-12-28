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

The published image name is `ghcr.io/bbartling/pybog-toolchain`. Publishing starts only after this build and the offline smoke test pass on the branch that owns the workflow.
