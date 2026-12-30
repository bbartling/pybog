---
title: Getting started
nav_order: 2
---

# Getting started

## Toolchain image

Everything runs in one Linux container with OpenModelica, Buildings Library v14.0.0, modelica-json, PyBog and BogCheck. Pull `latest`; for reproducible builds use the digest recorded in `pybog-toolchain.json`:

```bash
docker pull ghcr.io/bbartling/pybog-toolchain:latest
docker run --rm -v "$PWD:/work" -w /work ghcr.io/bbartling/pybog-toolchain:latest pybog doctor
```

Coding agents build inside this container by default, so each `.mo` is compiled against the real library.

## Point your coding agent

Clone this repository and give your agent:

- `AGENTS.md` for mandatory workflow rules
- `context/kitControlIntrol.txt` for the Python API
- `docs/ai-agent-workflow.md` for the CDL-first build loop (repo copy, not published here)

Describe the sequence in plain language. The agent authors a `.mo` file, independent requirement cases, and runs `pybog build`. You open the resulting `.bog` in licensed Niagara Workbench on Windows when you need a wiresheet review.

## Example build

```bash
docker run --rm -v "$PWD:/work" -w /work ghcr.io/bbartling/pybog-toolchain:latest \
  pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostat.mo \
  -o runs/build \
  --requirements examples/cdl_bogs/making_cdl/requirements/zone_cooling_thermostat.json \
  --check-model examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostatCheck.mo
```

See [Toolchain](toolchain.html) for Windows launchers and container mounts.

## Python package (optional)

PyBog is also published on PyPI (`pip install pybog`, Python 3.10+) for people who want to call it as a library or run `pybog station-check` on a Windows host next to Workbench. It cannot compile Modelica on its own; engineering builds still use the container.
