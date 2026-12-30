---
title: Toolchain
nav_order: 6
---

# Toolchain

Pins live in `toolchain/lock.json` and ship inside the container image. Default profile `buildings14` uses Buildings 14.0.0 and OpenModelica 1.26.3.

Published images use `ghcr.io/bbartling/pybog-toolchain@sha256:<digest>` only. Branch builds publish `sha-<commit>` digests; there is no moving `latest` for engineering.

Windows hosts keep licensed Niagara on the workstation. Docker Desktop runs the Linux compiler. Launchers under `toolchain/windows` mount the project read-only and an output directory writable.

```powershell
powershell -File toolchain\windows\Test-PyBogEnvironment.ps1
powershell -File toolchain\windows\Invoke-PyBog.ps1 -Project . build MySequence.mo -o runs\build
```

Inside the container or on Linux with `pybog bootstrap` already run:

```bash
pybog build MySequence.mo -o runs/build --requirements cases.json --check-model Driver.mo
```

`generate-test-pack` writes a Niagara test pack from one or more archives; it does not run Niagara.

Maintainer details for Guideline 36 sweep and validation harnesses remain in `validation/` and `tools/g36_official/` in the repository, not on this site.