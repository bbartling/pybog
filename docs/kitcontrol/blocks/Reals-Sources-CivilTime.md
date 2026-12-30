---
title: Reals.Sources.CivilTime
parent: kitControl block reference
nav_exclude: true
---

# Reals.Sources.CivilTime

LBNL Buildings v14.0.0 reference: [Reals.Sources.CivilTime](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Sources_CivilTime.html).

Fidelity: simulation-only.

Civil time equals simulation time for offline replay (cdl.compose.install_civil_time).

## Niagara lowering

No stock block; offline simulation uses cdlSim:CivilTime.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals.Sources;
model PyBogDocs_Reals_Sources_CivilTime "Minimal snippet for docs"
  CivilTime inst;
end PyBogDocs_Reals_Sources_CivilTime;
```
