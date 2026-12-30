---
title: Build & verification
nav_order: 5
---

# Build & verification

## Build gates

`pybog build` records separate stages: OpenModelica syntax, `translateModel` compilation, CDL validation, requirement trace when requested, CXF export, and offline archive checks. A failed stage keeps diagnostics and does not publish a `.bog`.

`--delivery` adds technician handoff gates: reference simulation and functional testing must PASS.

`pybog validate archive.bog` performs an offline structural check. `pybog report runs/build` prints the engineering report from a build directory.

## Export policy

Commissioning export refuses known mismatches: simulation-only blocks, offline substitutes, dropped parameters, and flatten placeholders. Exploratory policy may still write archives for inspection.

Approximate mappings can pass commissioning when the documented difference is acceptable; see per-block notes in the kitControl reference.

## BogCheck decode

BogCheck runs under Niagara `nre` on a licensed host with matching modules. PASS means the archive decodes, not that logic runs on a station. See `tools/bogcheck/` in the repository.

## Optional live station check

When a human owns Workbench and a throwaway station, they may import a `.bog` and watch Application Director for link activation errors. Agents must ask before any import or save; see `docs/station-parse-check.md` in the repo. Station-verified is separate from BogCheck PASS.