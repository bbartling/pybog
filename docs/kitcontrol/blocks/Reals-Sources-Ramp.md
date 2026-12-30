---
title: Reals.Sources.Ramp
parent: kitControl block reference
nav_exclude: true
---

# Reals.Sources.Ramp

LBNL Buildings v14.0.0 reference: [Reals.Sources.Ramp](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Sources_Ramp.html).

Fidelity: simulation-only.

Time-based ramp source for offline replay (cdl.compose.install_ramp_source).

## Niagara lowering

No stock block; offline simulation uses cdlSim:RampSource.

LBNL replay cases: lbnl.reals.sources.ramp.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals.Sources;
model PyBogDocs_Reals_Sources_Ramp "Minimal snippet for docs"
  Ramp inst;
end PyBogDocs_Reals_Sources_Ramp;
```
