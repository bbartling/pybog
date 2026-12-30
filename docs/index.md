---
title: Home
nav_order: 1
nav_exclude: true
permalink: /
---

# PyBog

PyBog turns HVAC control sequences written in Modelica CDL into Niagara `.bog` wire sheets built from stock kitControl blocks. No custom Niagara module is required.

Start with [Getting started](getting-started.html): install from PyPI, pull the pinned GHCR toolchain image, and point your coding agent at this repository.

The engineering path is Modelica CDL plus `pybog build`. Successful builds and BogCheck decode mean the archive is structurally valid on a host with Niagara modules installed; station behavior still needs your own verification when deployment matters.

Documentation for coding agents also lives in the repository root (`AGENTS.md`, excluded from this site on purpose).