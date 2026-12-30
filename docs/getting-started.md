---
title: Getting started
nav_order: 2
---

# Getting started

## Install

```bash
pip install pybog
```

The package targets Python 3.10 and newer. Release artifacts and the pinned compiler digest are on the [GitHub releases](https://github.com/bbartling/pybog/releases) page.

## Toolchain image

Engineering builds use a Linux container with OpenModelica, Buildings Library v14.0.0, modelica-json, and PyBog. On a workstation with Docker:

```bash
pybog bootstrap
pybog doctor
```

`bootstrap` pulls the digest recorded in `pybog-toolchain.json`. Development may use a locally built `pybog-toolchain:dev` image; production handoffs should use the pinned digest, not a moving tag.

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