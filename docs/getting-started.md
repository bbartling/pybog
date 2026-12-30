---
title: Getting started
nav_order: 2
---

# Getting started

## Toolchain image

Everything runs in one Linux container with OpenModelica, Buildings Library v14.0.0, modelica-json, PyBog and BogCheck. Use the digest recorded in `pybog-toolchain.json`, never a moving tag:

```bash
docker pull ghcr.io/bbartling/pybog-toolchain@sha256:2b5e5feb9dc5505d9c6df446d4575f177154cedad3f484733b45b719f5be9f3e
docker run --rm -v "$PWD:/work" -w /work ghcr.io/bbartling/pybog-toolchain@sha256:2b5e5feb9dc5505d9c6df446d4575f177154cedad3f484733b45b719f5be9f3e pybog doctor
```

Coding agents run every build and every revision inside this container, so each `.mo` is compiled against the real library.

## Point your coding agent

Clone this repository and give your agent:

- `AGENTS.md` for mandatory workflow rules
- `context/kitControlIntrol.txt` for the Python API
- `docs/ai-agent-workflow.md` for the CDL-first build loop (repo copy, not published here)

Describe the sequence in plain language. The agent authors a `.mo` file, independent requirement cases, and runs `pybog build`. You open the resulting `.bog` in licensed Niagara Workbench on Windows when you need a wiresheet review.

## Example build

```bash
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostat.mo \
  -o runs/build \
  --requirements examples/cdl_bogs/making_cdl/requirements/zone_cooling_thermostat.json \
  --check-model examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostatCheck.mo
```

See [Toolchain](toolchain.html) for Windows launchers and container mounts.

## Python package (optional)

PyBog is also published on PyPI (`pip install pybog`, Python 3.10+) for people who want to call it as a library or run `pybog station-check` on a Windows host next to Workbench. It cannot compile Modelica on its own; engineering builds still use the container.
