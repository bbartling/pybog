---
title: Writing CDL with an agent
nav_order: 3
---

# Writing CDL with an agent

PyBog expects every new sequence to start as Modelica CDL, not hand-wired Python.

The agent inspects the environment (`pybog doctor`), chooses CDL blocks with a stock Niagara mapping when the human asked for a deployable wiresheet, and runs `pybog build` with requirements and a check model when used.

Before picking blocks, read the [kitControl block reference](kitcontrol/index.html) fidelity glossary. Exact and approximate classes can export. Simulation-only classes may pass Modelica simulation but cannot save a stock archive.

When the importer reports a blocking finding, or a commissioning policy refuses export, report the finding and stop. Do not substitute a different block.

Revisions stay in CDL. Read the wiresheet DevNote first when changing an existing `.bog`, then re-run `pybog build` or `pybog convert` on the source to refresh export diagnostics.

Hand-wired `BogFolderBuilder` Python is a last resort after repeated CDL attempts fail, and only when the human agrees to lose CDL traceability.

Delivery handoffs to technicians should use `pybog build --delivery`, which requires PASS on reference simulation and functional testing in addition to CDL and archive gates.